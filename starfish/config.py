"""Configuration for Starfish by TAHRU."""

import os
from dataclasses import dataclass
from typing import Mapping

PROVIDERS = ("deepseek", "openai", "anthropic", "openai-compatible")

VALID_AGENT_COUNTS = (50, 100, 250, 500, 1000, 2000)

DEFAULT_BASE_URLS = {
    "deepseek": "https://api.deepseek.com",
    "openai": "https://api.openai.com/v1",
    "anthropic": "https://api.anthropic.com/v1",
}

DEFAULT_MODELS = {
    "deepseek": "deepseek-chat",
    "openai": "gpt-4o-mini",
    "anthropic": "claude-sonnet-4-5",
    "openai-compatible": "",
}


@dataclass(frozen=True)
class StarfishConfig:
    """Runtime configuration for one simulation."""

    provider: str
    api_key: str
    agent_count: int
    base_url: str
    model: str = ""

    def __repr__(self) -> str:
        """Redact the API key so it is never printed or logged."""
        return (
            "StarfishConfig("
            f"provider={self.provider!r}, "
            "api_key=<redacted>, "
            f"agent_count={self.agent_count}, "
            f"base_url={self.base_url!r}, "
            f"model={self.model!r} "
            ")"
        )


def load_config(
    provider: str = "deepseek",
    agent_count: int = 500,
    base_url: str | None = None,
    environ: Mapping[str, str] | None = None,
    *,
    model: str | None = None,
) -> StarfishConfig:
    """Load configuration from the environment.

    The API key is read from the STARFISH_API_KEY environment variable and is
    never printed or logged anywhere.
    """
    if environ is None:
        environ = os.environ

    if provider not in PROVIDERS:
        valid_providers = ", ".join(PROVIDERS)
        raise ValueError(
            f"Invalid provider '{provider}'. Valid providers: {valid_providers}"
        )

    if agent_count not in VALID_AGENT_COUNTS:
        valid_counts = ", ".join(str(count) for count in VALID_AGENT_COUNTS)
        raise ValueError(
            f"Invalid agent_count {agent_count}. Valid run sizes: {valid_counts}"
        )

    api_key = environ.get("STARFISH_API_KEY", "")
    if not api_key.strip():
        raise ValueError(
            "Missing STARFISH_API_KEY environment variable. "
            "Set STARFISH_API_KEY to your provider API key (bring your own key)."
        )

    if provider == "openai-compatible" and not base_url:
        raise ValueError(
            "The 'openai-compatible' provider requires an explicit base_url. "
            "Set base_url to your compatible API endpoint."
        )

    resolved_base_url = base_url or DEFAULT_BASE_URLS.get(provider, "")
    resolved_model = model or DEFAULT_MODELS.get(provider, "")

    return StarfishConfig(
        provider=provider,
        api_key=api_key,
        agent_count=agent_count,
        base_url=resolved_base_url,
        model=resolved_model,
    )
