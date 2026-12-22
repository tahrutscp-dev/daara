"""Provider clients for Starfish by TAHRU."""

import hashlib
import json
import random
import re
from dataclasses import dataclass
from typing import Callable

import httpx

from .config import DEFAULT_MODELS, StarfishConfig


@dataclass(frozen=True)
class Usage:
    """Token usage returned by a provider or estimated by a mock."""

    prompt_tokens: int
    completion_tokens: int
    total_tokens: int


@dataclass(frozen=True)
class ChatResult:
    """Normalized completion result from any provider."""

    content: str
    usage: Usage
    model: str


class ProviderError(Exception):
    """Raised when a provider request fails or returns malformed data.

    Error messages never contain the API key.
    """


def _truncate(text: str, limit: int = 200) -> str:
    """Return a short, safe body snippet for error messages."""
    text = text.strip().replace("\n", " ")
    if len(text) <= limit:
        return text
    return text[:limit] + "..."


class OpenAICompatibleClient:
    """OpenAI-compatible chat completions client."""

    def __init__(
        self,
        config: StarfishConfig,
        transport: httpx.BaseTransport | None = None,
        timeout: float = 60.0,
    ) -> None:
        self._config = config
        self._transport = transport
        self._timeout = timeout

    def _redact(self, text: str) -> str:
        """Redact the configured API key if it appears in text."""
        key = self._config.api_key
        if not key:
            return text
        return text.replace(key, "<redacted>")

    def _safe_body_snippet(self, text: str) -> str:
        """Redact and truncate a response body for error messages."""
        return _truncate(self._redact(text))

    def _resolve_model(self) -> str:
        model = self._config.model or DEFAULT_MODELS.get(self._config.provider, "")
        if not model:
            raise ProviderError(
                "No model selected. Pass model explicitly or configure a provider "
                "default model in DEFAULT_MODELS."
            )
        return model

    def _post(
        self, url: str, headers: dict[str, str], body: dict
    ) -> httpx.Response:
        if self._transport is None:
            client = httpx.Client(timeout=self._timeout)
        else:
            client = httpx.Client(transport=self._transport, timeout=self._timeout)
        try:
            return client.post(url, headers=headers, json=body)
        finally:
            client.close()

    def complete(
        self,
        messages: list[dict],
        temperature: float = 0.7,
        max_tokens: int | None = None,
    ) -> ChatResult:
        """Call the provider and return a normalized ChatResult.

        Retries once on HTTP 429, 5xx responses, or httpx transport errors.
        Other 4xx responses raise ProviderError immediately.
        """
        model = self._resolve_model()
        url = f"{self._config.base_url.rstrip('/')}/chat/completions"
        headers = {"Authorization": f"Bearer {self._config.api_key}"}
        body: dict = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
        }
        if max_tokens is not None:
            body["max_tokens"] = max_tokens

        for attempt in range(2):
            try:
                response = self._post(url, headers, body)
            except httpx.TransportError as exc:
                if attempt == 0:
                    continue
                raise ProviderError(
                    f"Transport error while calling provider: "
                    f"{self._redact(str(exc))}"
                ) from exc

            if response.status_code == 429 or response.status_code >= 500:
                if attempt == 0:
                    continue
                raise ProviderError(
                    f"Provider returned HTTP {response.status_code}: "
                    f"{self._safe_body_snippet(response.text)}"
                )

            if response.status_code >= 400:
                raise ProviderError(
                    f"Provider returned HTTP {response.status_code}: "
                    f"{self._safe_body_snippet(response.text)}"
                )

            try:
                data = response.json()
            except (json.JSONDecodeError, ValueError) as exc:
                raise ProviderError("Provider returned malformed JSON.") from exc

            try:
                content = data["choices"][0]["message"]["content"]
            except (KeyError, IndexError, TypeError) as exc:
                raise ProviderError(
                    "Provider response is missing choices[0].message.content."
                ) from exc

            if content is None or not isinstance(content, str):
                raise ProviderError(
                    "Provider response content is missing or not a string."
                )

            usage_data = data.get("usage") or {}
            if not isinstance(usage_data, dict):
                usage_data = {}

            def to_int(value: object) -> int:
                try:
                    return int(value or 0)  # type: ignore[arg-type]
                except (TypeError, ValueError):
                    return 0

            usage = Usage(
                prompt_tokens=to_int(usage_data.get("prompt_tokens")),
                completion_tokens=to_int(usage_data.get("completion_tokens")),
                total_tokens=to_int(usage_data.get("total_tokens")),
            )

            return ChatResult(content=content, usage=usage, model=model)

        raise ProviderError("Provider request failed after retry.")


class MockChatClient:
    """Deterministic demo double that performs no network access."""

    def __init__(
        self, responder: Callable[[list[dict]], str] | None = None
    ) -> None:
        self.responder = responder

    def complete(
        self,
        messages: list[dict],
        temperature: float = 0.7,
        max_tokens: int | None = None,
    ) -> ChatResult:
        """Return a deterministic ChatResult from the mock responder."""
        if self.responder is not None:
            content = self.responder(messages)
            if not isinstance(content, str):
                content = str(content)
        else:
            content = self._default_responder(messages)

        prompt_chars = sum(len(str(msg.get("content", ""))) for msg in messages)
        completion_chars = len(content)
        usage = Usage(
            prompt_tokens=prompt_chars // 4,
            completion_tokens=completion_chars // 4,
            total_tokens=(prompt_chars + completion_chars) // 4,
        )
        return ChatResult(content=content, usage=usage, model="mock")

    def _default_responder(self, messages: list[dict]) -> str:
        combined = "\n".join(str(msg.get("content", "")) for msg in messages)

        if "STARFISH_AUDIENCE" in combined:
            # Job 049: deterministic per-launch pond size for offline
            # runs, hash-seeded from the launch inputs the same way
            # _deterministic_batch seeds its reactions.
            serialized = json.dumps(messages, sort_keys=True, default=str).encode("utf-8")
            digest = hashlib.sha256(serialized).digest()
            seed = int.from_bytes(digest[:8], "big")
            rng = random.Random(seed)
            reply: dict = {"reachable_audience": rng.randint(5000, 400000)}
            if "STARFISH_REACH" in combined:
                # Job 050: deterministic per-channel fits and an
                # activation rate for the extended estimate, derived
                # from the same hash seed so a given launch + reach
                # always judges the same way offline.
                reach_data = self._mock_reach_from_messages(messages)
                fits = {}
                for channel in sorted(reach_data):
                    fits[channel] = round(rng.uniform(0.05, 0.85), 3)
                reply["channel_fits"] = fits
                reply["base_activation_rate"] = round(rng.uniform(0.03, 0.25), 3)
            return json.dumps(reply)

        if "STARFISH_SYNTHESIS" in combined:
            return json.dumps(
                {
                    "hook": "[DEMO] A calm, durable improvement path emerges.",
                    "top_changes": [
                        "Clarify the public demo example.",
                        "Add an explicit confidence disclaimer.",
                        "Tighten the tail-risk wording in week one.",
                    ],
                    "killer_comment": "The demo is clear, but the disclaimer makes it trustworthy.",
                }
            )

        if "STARFISH_BATCH" in combined:
            batch_size = self._read_batch_size(combined)
            return json.dumps(self._deterministic_batch(batch_size, messages))

        return json.dumps(
            {
                "exposed": 0,
                "primary": 0,
                "secondary": 0,
                "comments": 0,
                "sentiment": 0.0,
                "notable_comment": "No mock reaction triggered.",
            }
        )

    @staticmethod
    def _read_batch_size(combined: str) -> int:
        match = re.search(r"Batch size:\s*(\d+)", combined)
        return int(match.group(1)) if match else 0

    @staticmethod
    def _mock_reach_from_messages(messages: list[dict]) -> dict:
        """Job 050: recover the channel counts from the reach JSON line
        the extended audience prompt embeds, so the mock can answer a
        fit for exactly the channels the launcher entered."""
        for msg in messages:
            content = str(msg.get("content", ""))
            marker = "Launcher reach (JSON): "
            if marker not in content:
                continue
            raw = content.split(marker, 1)[1].split("\n", 1)[0]
            try:
                data = json.loads(raw)
            except (ValueError, TypeError):
                return {}
            channels = data.get("channels") if isinstance(data, dict) else None
            if isinstance(channels, dict):
                return {
                    str(channel): count
                    for channel, count in channels.items()
                    if isinstance(count, (int, float)) and not isinstance(count, bool)
                }
            return {}
        return {}

    @staticmethod
    def _deterministic_batch(batch_size: int, messages: list[dict]) -> dict:
        serialized = json.dumps(messages, sort_keys=True, default=str).encode("utf-8")
        digest = hashlib.sha256(serialized).digest()
        seed = int.from_bytes(digest[:8], "big")

        rng = random.Random(seed)
        exposed = rng.randint(0, batch_size)
        primary = rng.randint(0, exposed)
        remaining = exposed - primary
        secondary = rng.randint(0, remaining)
        comments = remaining - secondary
        sentiment = round(rng.uniform(-1.0, 1.0), 3)

        return {
            "exposed": exposed,
            "primary": primary,
            "secondary": secondary,
            "comments": comments,
            "sentiment": sentiment,
            "notable_comment": "This looks promising, but I would wait for early results.",
        }
