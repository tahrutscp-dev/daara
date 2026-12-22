"""Job 050: the launcher's current reach — parsing and sanitising.

Reach is self-reported by the user on the run form: per-channel audience
counts (their GitHub followers, their email list, ...) plus the languages
the launch itself is in. It is never fetched or verified. These helpers
turn whatever arrived — form JSON, API payloads, test dicts — into one
sanitised shape the estimate step and the engine can trust:

- ``channels``: ``{channel: count}`` aggregated per channel, counts > 0
  only. Garbage counts (negative, non-numeric, booleans) coerce to zero
  and drop out, so a malformed entry can never poison a run.
- ``entries``: the sanitised ``[{"channel": ..., "count": ...}]`` list,
  in first-seen order — what metadata stamps as "as entered".
- ``languages``: cleaned launch-language names (``["English"]`` when the
  user named none).
- ``has_reach``: True when at least one channel carries a real count.
  No reach means the run behaves exactly as it did before Job 050.
"""
from __future__ import annotations

import math
from typing import Any

# (key, form label) — the channels the run form offers.
REACH_CHANNELS: tuple[tuple[str, str], ...] = (
    ("github", "GitHub followers"),
    ("x", "X (Twitter) followers"),
    ("youtube", "YouTube subscribers"),
    ("tiktok", "TikTok followers"),
    ("instagram", "Instagram followers"),
    ("facebook", "Facebook followers / page likes"),
    ("email", "Email list"),
    ("community", "Community (Discord, forum, group)"),
    ("other", "Other audience"),
)

REACH_CHANNEL_KEYS: tuple[str, ...] = tuple(key for key, _ in REACH_CHANNELS)

_MAX_CHANNELS = 20
_MAX_COUNT = 10**12
_MAX_CHANNEL_NAME = 40
_MAX_LANGUAGES = 5
_MAX_LANGUAGE_NAME = 40


def coerce_count(value: Any) -> int:
    """Coerce one entered count to a non-negative int; garbage is zero."""
    if isinstance(value, bool):
        return 0
    if isinstance(value, (int, float)):
        number = float(value)
    elif isinstance(value, str):
        try:
            number = float(value.strip().replace(",", ""))
        except ValueError:
            return 0
    else:
        return 0
    if not math.isfinite(number):
        return 0
    return max(0, min(_MAX_COUNT, int(round(number))))


def sanitize_reach_channels(raw: Any) -> list[dict] | None:
    """Sanitise a raw reach_channels value.

    Returns None when ``raw`` is None (field absent — the caller leaves
    the inputs untouched), otherwise the list of ``{"channel", "count"}``
    entries with a real count, in first-seen order.
    """
    if raw is None:
        return None
    if not isinstance(raw, list):
        return []
    entries: list[dict] = []
    seen: set[str] = set()
    for item in raw[:_MAX_CHANNELS]:
        if not isinstance(item, dict):
            continue
        channel = item.get("channel")
        if not isinstance(channel, str):
            continue
        channel = channel.strip().lower()[:_MAX_CHANNEL_NAME]
        if not channel or channel in seen:
            continue
        count = coerce_count(item.get("count"))
        if count <= 0:
            continue
        seen.add(channel)
        entries.append({"channel": channel, "count": count})
    return entries


def sanitize_launch_languages(raw: Any) -> list[str] | None:
    """Sanitise a raw launch_languages value (None when absent)."""
    if raw is None:
        return None
    if isinstance(raw, str):
        raw = [part for part in raw.split(",")]
    if not isinstance(raw, list):
        return []
    languages: list[str] = []
    for item in raw:
        if not isinstance(item, str):
            continue
        name = item.strip()[:_MAX_LANGUAGE_NAME]
        if name and name not in languages:
            languages.append(name)
        if len(languages) >= _MAX_LANGUAGES:
            break
    return languages


def parse_reach(inputs: dict) -> dict:
    """Parse the reach inputs out of a run's inputs dict.

    Always returns the full shape; ``has_reach`` is False for a cold
    launch (no channel with a real count), which is the pre-Job-050
    behaviour everywhere downstream.
    """
    entries = sanitize_reach_channels(inputs.get("reach_channels")) or []
    languages = sanitize_launch_languages(inputs.get("launch_languages")) or []
    channels: dict[str, int] = {}
    for entry in entries:
        channels[entry["channel"]] = channels.get(entry["channel"], 0) + entry["count"]
    return {
        "channels": channels,
        "entries": entries,
        "languages": languages or ["English"],
        "has_reach": bool(channels),
    }
