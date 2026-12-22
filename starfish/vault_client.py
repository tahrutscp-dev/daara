from __future__ import annotations

import logging
import math
import os
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Mapping

import httpx

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class VaultConfig:
    """Client-side vault connection settings.

    The key is intentionally redacted from ``repr``.
    """

    url: str
    key: str

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> VaultConfig | None:
        """Return a config only when both vault env vars are non-empty."""
        if env is None:
            env = os.environ

        url = str(env.get("STARFISH_VAULT_URL", "")).strip()
        key = str(env.get("STARFISH_VAULT_KEY", "")).strip()

        if not url or not key:
            return None

        return cls(url=url.rstrip("/"), key=key)

    def __repr__(self) -> str:
        return f"VaultConfig(url={self.url!r}, key='[REDACTED]')"


class VaultError(Exception):
    """Safe vault error.

    ``safe_message`` must never contain a key, a bearer token, or a raw
    response body beyond a short scrubbed excerpt.
    """

    def __init__(self, status: int | None, safe_message: str):
        self.status = status
        self.safe_message = safe_message
        super().__init__(safe_message)

    def __str__(self) -> str:
        return self.safe_message


@dataclass(frozen=True)
class ScoreRequest:
    """Request shape accepted by :meth:`VaultClient.score_run`.

    The curve is stored as ``(day, value)`` pairs and converted to a list of
    ``[day, value]`` pairs when serialized.
    """

    pack_slug: str
    agent_count: int
    curve: tuple[tuple[int, int], ...]
    day_summaries: tuple[dict[str, Any], ...] = ()
    reachable_audience: int = 10000
    seed: int = 42

    def to_payload(self) -> dict[str, Any]:
        """Return the JSON payload for ``POST /v1/score``."""
        return {
            "pack_slug": self.pack_slug,
            "agent_count": self.agent_count,
            "curve": [[day, value] for day, value in self.curve],
            "day_summaries": list(self.day_summaries),
            "reachable_audience": self.reachable_audience,
            "seed": self.seed,
        }


def _redact(text: str, key: str) -> str:
    """Redact a key and bearer-token form from a string."""
    if not text:
        return text

    if key:
        text = text.replace(key, "[REDACTED]")
        text = text.replace(f"Bearer {key}", "Bearer [REDACTED]")

    return text


@dataclass(frozen=True)
class ScoreResponse:
    """Parsed convergence response from the vault or an open fallback."""

    convergence_score: float
    direction: str
    source: str
    stamp: str | None = None
    usage: dict[str, Any] = field(default_factory=dict)
    fallback: bool = False

    @classmethod
    def from_payload(cls, data: dict[str, Any], source: str) -> ScoreResponse:
        """Validate and construct a score response.

        Raises ``VaultError`` for any bad shape or out-of-range value.
        """
        if not isinstance(data, dict):
            raise VaultError(None, "Score response payload must be a JSON object")

        if source not in {"vault", "local_basic", "mock"}:
            raise VaultError(None, "Unknown convergence source")

        raw_score = data.get("convergence_score")
        if isinstance(raw_score, bool) or not isinstance(raw_score, (int, float)):
            raise VaultError(
                None, "convergence_score must be a number between 0 and 1"
            )
        score = float(raw_score)
        if not math.isfinite(score) or score < 0.0 or score > 1.0:
            raise VaultError(
                None, "convergence_score must be a number between 0 and 1"
            )

        direction = data.get("direction")
        if not isinstance(direction, str) or direction not in {
            "viral",
            "steady",
            "flat",
        }:
            raise VaultError(
                None, "direction must be one of: viral, steady, flat"
            )

        stamp = data.get("stamp")
        if stamp is not None and not isinstance(stamp, str):
            raise VaultError(None, "stamp must be a string or null")

        usage = data.get("usage", {})
        if not isinstance(usage, dict):
            raise VaultError(None, "usage must be an object")

        return cls(
            convergence_score=score,
            direction=direction,
            source=source,
            stamp=stamp,
            usage=usage,
        )

    def as_metadata(self) -> dict[str, Any]:
        """Return metadata keys for the run result.

        The stamp is included only when set.
        """
        metadata: dict[str, Any] = {
            "convergence_score": self.convergence_score,
            "convergence_direction": self.direction,
            "convergence_source": self.source,
        }
        if self.stamp is not None:
            metadata["convergence_stamp"] = self.stamp
        if self.fallback:
            metadata["convergence_fallback"] = True
        return metadata


def local_basic_score(request: ScoreRequest) -> ScoreResponse:
    """Return a deterministic open basic score from the curve only.

    This is intentionally simple open arithmetic and is labeled as such. It
    does not call the vault and does not use any proprietary method.
    """
    final_value = request.curve[-1][1] if request.curve else 0
    audience = max(request.reachable_audience, 1)

    ratio = final_value / audience
    score = min(1.0, max(0.0, ratio))

    if score >= 0.5:
        direction = "viral"
    elif score >= 0.1:
        direction = "steady"
    else:
        direction = "flat"

    return ScoreResponse(
        convergence_score=score,
        direction=direction,
        source="local_basic",
        stamp="LOCAL BASIC",
    )


class VaultClient:
    """Synchronous httpx client for the Starfish vault API."""

    is_mock = False

    def __init__(
        self,
        config: VaultConfig,
        transport: httpx.BaseTransport | None = None,
        timeout: float = 15.0,
        max_retries: int = 2,
        sleep_fn: Callable[[float], None] = time.sleep,
    ) -> None:
        self.config = config
        self.timeout = timeout
        self.max_retries = max_retries
        self.sleep_fn = sleep_fn

        self._client = httpx.Client(
            base_url=config.url,
            timeout=timeout,
            transport=transport,
            headers={"Authorization": f"Bearer {config.key}"},
        )

    def score_run(self, request: ScoreRequest) -> ScoreResponse:
        """POST ``/v1/score`` and return a validated score response.

        Retries ``429``, ``5xx``, and ``httpx.TransportError`` up to
        ``max_retries`` extra attempts with a short backoff.
        """
        payload = request.to_payload()

        for attempt in range(self.max_retries + 1):
            try:
                response = self._client.post("/v1/score", json=payload)
            except httpx.TransportError as exc:
                if attempt >= self.max_retries:
                    self._raise_transport_error(exc)
                self._sleep_backoff(attempt)
                continue

            status = response.status_code

            if status == 429 or status >= 500:
                response.close()
                if attempt >= self.max_retries:
                    self._raise_http_error(status)
                self._sleep_backoff(attempt)
                continue

            if status >= 400:
                response.close()
                self._raise_http_error(status)

            try:
                data = response.json()
            except ValueError as exc:
                raise VaultError(status, "Vault returned invalid JSON") from exc

            return ScoreResponse.from_payload(data, source="vault")

        raise VaultError(None, "Vault request failed after retries")

    def health(self) -> dict[str, Any]:
        """GET ``/v1/health``."""
        response = self._client.get("/v1/health")
        self._ensure_success(response)
        return self._parse_json(response)

    def usage(self) -> dict[str, Any]:
        """GET ``/v1/usage``."""
        response = self._client.get("/v1/usage")
        self._ensure_success(response)
        return self._parse_json(response)

    def close(self) -> None:
        """Close the underlying httpx client."""
        self._client.close()

    def __enter__(self) -> VaultClient:
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.close()

    def _ensure_success(self, response: httpx.Response) -> None:
        if response.status_code >= 400:
            status = response.status_code
            response.close()
            self._raise_http_error(status)

    @staticmethod
    def _parse_json(response: httpx.Response) -> dict[str, Any]:
        try:
            data = response.json()
        except ValueError as exc:
            raise VaultError(
                response.status_code, "Vault returned invalid JSON"
            ) from exc

        if not isinstance(data, dict):
            raise VaultError(
                response.status_code, "Vault response must be a JSON object"
            )

        return dict(data)

    def _sleep_backoff(self, attempt: int) -> None:
        delay = 0.25 * (2**attempt)
        self.sleep_fn(delay)

    def _raise_http_error(self, status: int) -> None:
        raise VaultError(status, f"Vault API request failed with HTTP {status}")

    def _raise_transport_error(self, exc: httpx.TransportError) -> None:
        safe_message = _redact(str(exc), self.config.key)
        raise VaultError(
            None, f"Vault request transport error: {safe_message}"
        )


class MockVaultClient:
    """Deterministic mock vault with no network.

    ``is_mock`` is ``True`` and every response is stamped ``DEMO``.
    """

    is_mock = True

    def score_run(self, request: ScoreRequest) -> ScoreResponse:
        """Return a deterministic mock score from the same open request shape."""
        final_value = request.curve[-1][1] if request.curve else 0
        audience = max(request.reachable_audience, 1)

        ratio = final_value / audience
        score = round(min(1.0, max(0.0, ratio * 0.9)), 6)

        if score >= 0.5:
            direction = "viral"
        elif score >= 0.1:
            direction = "steady"
        else:
            direction = "flat"

        return ScoreResponse(
            convergence_score=score,
            direction=direction,
            source="mock",
            stamp="DEMO",
            usage={"mock": True},
        )

    def health(self) -> dict[str, Any]:
        return {"status": "ok", "mock": True, "stamp": "DEMO"}

    def usage(self) -> dict[str, Any]:
        return {
            "tier": "mock",
            "window": "mock",
            "requests_used": 0,
            "requests_remaining": 0,
            "mock": True,
            "stamp": "DEMO",
        }

    def close(self) -> None:
        return None

    def __enter__(self) -> MockVaultClient:
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        return None


def resolve_convergence_score(
    request: ScoreRequest,
    client: VaultClient | MockVaultClient | None = None,
    env: Mapping[str, str] | None = None,
) -> ScoreResponse:
    """Resolve a score without letting vault failures escape.

    Priority:

    1. Explicit ``client``.
    2. Env-configured ``VaultClient``.
    3. Local basic scoring.
    """
    source_client: VaultClient | MockVaultClient | None = client

    if source_client is not None:
        try:
            return source_client.score_run(request)
        except VaultError as exc:
            return _loud_fallback(request, exc)

    config = VaultConfig.from_env(env)
    if config is not None:
        vault_client = VaultClient(config)
        try:
            return vault_client.score_run(request)
        except VaultError as exc:
            return _loud_fallback(request, exc)
        finally:
            vault_client.close()

    return local_basic_score(request)


def _loud_fallback(request: ScoreRequest, exc: VaultError) -> ScoreResponse:
    """Fall back to local basic scoring, loudly.

    A vault was configured or supplied but the call failed: the run
    still completes on the open basic score, the result metadata
    carries the fallback flag, and a warning is logged. The error's
    safe message never contains a key or a raw response body.
    """
    logger.warning(
        "Vault convergence call failed (%s); falling back to local basic scoring",
        exc.safe_message,
    )
    basic = local_basic_score(request)
    return ScoreResponse(
        convergence_score=basic.convergence_score,
        direction=basic.direction,
        source=basic.source,
        stamp="LOCAL BASIC (vault unavailable)",
        usage=basic.usage,
        fallback=True,
    )
