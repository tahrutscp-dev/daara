"""Derived run insights for Starfish by TAHRU result pages.

Turns a serialized run result (curve, hook, changes, killer comment and
the transcript in its metadata) into the story of the run: a verdict line,
pattern findings, cleaned day-by-day summaries, and highlight turns with
the agent cards behind them. Every number is computed from the run's own
transcript and result data; nothing here is canned text.

The function is defensive: a missing or malformed transcript yields an
empty structure instead of an exception, so a result page can always
render whatever data a run actually carries.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional


_EMPTY: Dict[str, Any] = {
    "verdict": "",
    "counts": {"shares": 0, "comments": 0, "pushback": 0, "ignores": 0},
    "patterns": [],
    "day_summaries": [],
    "highlights": {"shares": [], "pushback": []},
}

_ACTION_TO_COUNT = {
    "share": "shares",
    "comment": "comments",
    "pushback": "pushback",
    "ignore": "ignores",
}


def _as_int(value: Any, default: int = 0) -> int:
    if isinstance(value, bool):
        return default
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _as_float(value: Any, default: float = 0.0) -> float:
    if isinstance(value, bool):
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _agent_for(
    agents_by_id: Dict[int, Dict[str, Any]], turn: Dict[str, Any]
) -> Dict[str, Any]:
    agent_id = turn.get("agent_id")
    if isinstance(agent_id, int):
        return agents_by_id.get(agent_id, {})
    return {}


def _card_of(agent: Dict[str, Any]) -> Dict[str, Any]:
    card = agent.get("card")
    return card if isinstance(card, dict) else {}


def _card_text(card: Dict[str, Any], key: str) -> str:
    value = card.get(key)
    return value.strip() if isinstance(value, str) and value.strip() else ""


def build_insights(result: dict) -> dict:
    """Build deterministic insights from a serialized run result.

    Returns a dict with ``verdict``, ``counts``, ``patterns``,
    ``day_summaries`` and ``highlights``. Returns the empty structure
    when the result carries no usable transcript.
    """
    if not isinstance(result, dict):
        return _empty()

    metadata = result.get("metadata")
    if not isinstance(metadata, dict):
        metadata = {}

    transcript = metadata.get("transcript")
    if not isinstance(transcript, dict):
        transcript = result.get("transcript")
    if not isinstance(transcript, dict):
        return _empty()

    agents_list = transcript.get("agents")
    turns_list = transcript.get("turns")
    if not isinstance(agents_list, list) or not isinstance(turns_list, list):
        return _empty()

    agents_by_id: Dict[int, Dict[str, Any]] = {}
    for agent in agents_list:
        if isinstance(agent, dict) and isinstance(agent.get("id"), int):
            agents_by_id[agent["id"]] = agent

    counts = {"shares": 0, "comments": 0, "pushback": 0, "ignores": 0}
    turns: List[Dict[str, Any]] = []
    for turn in turns_list:
        if not isinstance(turn, dict):
            continue
        turns.append(turn)
        key = _ACTION_TO_COUNT.get(str(turn.get("action") or ""))
        if key:
            counts[key] += 1
    if not turns:
        return _empty()

    day_summaries = _clean_day_summaries(transcript.get("day_summaries"))

    curve_label = str(metadata.get("curve_label") or "stars")
    day7_value = _day_value(result.get("curve"), 7)
    reachable = _as_int(metadata.get("reachable_audience"), 0)

    verdict = _verdict(day7_value, reachable, curve_label, counts)
    patterns = _patterns(turns, agents_by_id, day_summaries, counts)
    highlights = _highlights(turns, agents_by_id)

    return {
        "verdict": verdict,
        "counts": counts,
        "patterns": patterns,
        "day_summaries": day_summaries,
        "highlights": highlights,
    }


def _empty() -> dict:
    return {
        "verdict": "",
        "counts": {"shares": 0, "comments": 0, "pushback": 0, "ignores": 0},
        "patterns": [],
        "day_summaries": [],
        "highlights": {"shares": [], "pushback": []},
    }


def _clean_day_summaries(raw: Any) -> List[Dict[str, Any]]:
    cleaned: List[Dict[str, Any]] = []
    if not isinstance(raw, list):
        return cleaned
    for entry in raw:
        if not isinstance(entry, dict):
            continue
        notes = entry.get("notable_comments")
        notes_clean: List[str] = []
        if isinstance(notes, list):
            for note in notes:
                if isinstance(note, str) and note.strip() and note not in notes_clean:
                    notes_clean.append(note)
        cleaned.append(
            {
                "day": _as_int(entry.get("day")),
                "exposed": _as_int(entry.get("exposed")),
                "primary": _as_int(entry.get("primary")),
                "secondary": _as_int(entry.get("secondary")),
                "comments": _as_int(entry.get("comments")),
                "sentiment": round(_as_float(entry.get("sentiment")), 2),
                "notable_comments": notes_clean,
            }
        )
    cleaned.sort(key=lambda item: item["day"])
    return cleaned


def _day_value(curve: Any, target: int) -> Optional[int]:
    if not isinstance(curve, list):
        return None
    for point in curve:
        if isinstance(point, dict) and _as_int(point.get("day"), -1) == target:
            return _as_int(point.get("value"))
    return None


def _verdict(
    day7_value: Optional[int],
    reachable: int,
    curve_label: str,
    counts: Dict[str, int],
) -> str:
    if day7_value is None:
        return ""
    shares = counts["shares"]
    pushback = counts["pushback"]
    # Job 055: the day-7 number is the reachable crowd the simulation
    # moves through, not a forecast of the curve's unit (stars, readers,
    # buyers) actually collected — phrase it as reach, never as the
    # unit achieved by day 7. curve_label stays in the signature for
    # callers; the sentence no longer spends it as an achievement.
    if reachable > 0 and day7_value >= reachable:
        lead = (
            "a full-reach run — the crowd reaches the whole reachable "
            f"audience of {reachable:,} inside seven days"
        )
    elif reachable > 0 and day7_value >= reachable * 0.5:
        lead = (
            f"a strong run — the crowd reaches {day7_value:,} inside seven "
            f"days, over half the reachable audience of {reachable:,}"
        )
    elif day7_value >= 1000:
        lead = f"a viral-leaning run — the crowd reaches {day7_value:,} inside seven days"
    elif day7_value >= 100:
        lead = f"a steady run — the crowd reaches {day7_value:,} inside seven days"
    else:
        lead = f"a flat run — the crowd reaches {day7_value:,} inside seven days"
    return (
        f"Verdict: {lead}, on {shares} shares against {pushback} pushbacks "
        f"from the crowd."
    )


def _patterns(
    turns: List[Dict[str, Any]],
    agents_by_id: Dict[int, Dict[str, Any]],
    day_summaries: List[Dict[str, Any]],
    counts: Dict[str, int],
) -> List[Dict[str, str]]:
    patterns: List[Dict[str, str]] = []

    share_turns = [t for t in turns if t.get("action") == "share"]
    pushback_turns = [t for t in turns if t.get("action") == "pushback"]

    # 1. Who moved first, and when the general public arrived.
    day1_sector = sum(
        1 for t in share_turns if _as_int(t.get("day")) == 1 and t.get("layer") == "sector"
    )
    day1_general = sum(
        1 for t in share_turns if _as_int(t.get("day")) == 1 and t.get("layer") == "general"
    )
    total_sector = sum(1 for t in share_turns if t.get("layer") == "sector")
    total_general = sum(1 for t in share_turns if t.get("layer") == "general")
    arrival_day: Optional[int] = None
    shares_by_day: Dict[int, List[Dict[str, Any]]] = {}
    for turn in share_turns:
        shares_by_day.setdefault(_as_int(turn.get("day")), []).append(turn)
    for day in sorted(shares_by_day):
        day_shares = shares_by_day[day]
        general = sum(1 for t in day_shares if t.get("layer") == "general")
        if day_shares and general >= max(1, len(day_shares) * 0.25):
            arrival_day = day
            break
    if arrival_day is None:
        arrival_text = (
            "The general public never took a real share of the sharing — "
            "this stayed inside the sector crowd all week."
        )
    elif arrival_day == 1:
        arrival_text = "The general public was in from day 1."
    else:
        arrival_text = f"The general public arrived on day {arrival_day}."
    patterns.append(
        {
            "title": "Who moved first",
            "text": (
                f"Day 1 sharing came from the sector crowd: {day1_sector} sector "
                f"shares against {day1_general} from the general public. Across "
                f"the week the sector shared {total_sector} times and the general "
                f"public {total_general} times. {arrival_text}"
            ),
        }
    )

    # 2. Where sharing concentrated (platforms of the sharing agents).
    platform_counts: Dict[str, int] = {}
    for turn in share_turns:
        agent = _agent_for(agents_by_id, turn)
        platform = _card_text(_card_of(agent), "platform_home")
        if platform:
            platform_counts[platform] = platform_counts.get(platform, 0) + 1
    if platform_counts and share_turns:
        top = sorted(platform_counts.items(), key=lambda kv: (-kv[1], kv[0]))[:3]
        parts = [
            f"{name} ({count}, {count / len(share_turns) * 100:.0f}% of shares)"
            for name, count in top
        ]
        patterns.append(
            {
                "title": "Where sharing concentrated",
                "text": "Sharing concentrated on " + "; ".join(parts) + ".",
            }
        )

    # 3. Where it stalled.
    later = [ds for ds in day_summaries if ds["day"] > 1]
    if later:
        stall = min(later, key=lambda ds: (ds["primary"] + ds["secondary"], ds["day"]))
        coldest = min(day_summaries, key=lambda ds: (ds["sentiment"], ds["day"]))
        patterns.append(
            {
                "title": "Where it stalled",
                "text": (
                    f"Momentum was thinnest on day {stall['day']}: "
                    f"{stall['primary'] + stall['secondary']} spread actions from "
                    f"{stall['exposed']} reached. The coldest reaction came on "
                    f"day {coldest['day']} (sentiment {coldest['sentiment']:+.2f})."
                ),
            }
        )

    # 4. The argument: shares vs pushback, and the sentiment arc.
    if day_summaries:
        first = day_summaries[0]
        last = day_summaries[-1]
        patterns.append(
            {
                "title": "The argument",
                "text": (
                    f"The crowd shared {counts['shares']} times, commented "
                    f"{counts['comments']} times and pushed back "
                    f"{counts['pushback']} times. Sentiment moved from "
                    f"{first['sentiment']:+.2f} on day {first['day']} to "
                    f"{last['sentiment']:+.2f} on day {last['day']}."
                ),
            }
        )

    # 5. The pushback behind the fixes.
    if pushback_turns:
        by_day: Dict[int, int] = {}
        archetypes: Dict[str, int] = {}
        for turn in pushback_turns:
            by_day[_as_int(turn.get("day"))] = by_day.get(_as_int(turn.get("day")), 0) + 1
            archetype = str(turn.get("archetype") or "").strip()
            if archetype:
                archetypes[archetype] = archetypes.get(archetype, 0) + 1
        peak_day = max(by_day.items(), key=lambda kv: (kv[1], -kv[0]))[0]
        top_archetypes = sorted(archetypes.items(), key=lambda kv: (-kv[1], kv[0]))[:2]
        archetype_text = ", ".join(
            f"{name} ({count})" for name, count in top_archetypes
        )
        strongest = _strongest(pushback_turns, agents_by_id)
        quote = ""
        if strongest is not None:
            quote = f' The strongest pushback, from a {strongest["archetype"]} on day {strongest["day"]}: “{strongest["text"]}”'
        patterns.append(
            {
                "title": "The pushback behind the fixes",
                "text": (
                    f"The crowd pushed back {len(pushback_turns)} times, hardest "
                    f"on day {peak_day}"
                    + (f", led by {archetype_text}" if archetype_text else "")
                    + f". The fixes below answer this resistance.{quote}"
                ),
            }
        )

    return patterns


def _enrich(
    turn: Dict[str, Any], agents_by_id: Dict[int, Dict[str, Any]]
) -> Optional[Dict[str, Any]]:
    text = turn.get("text")
    if not isinstance(text, str) or not text.strip():
        return None
    agent = _agent_for(agents_by_id, turn)
    card = _card_of(agent)
    return {
        "day": _as_int(turn.get("day")),
        "action": str(turn.get("action") or ""),
        "text": text.strip(),
        "archetype": str(turn.get("archetype") or agent.get("archetype") or ""),
        "layer": str(turn.get("layer") or _card_text(card, "layer") or ""),
        "sector": _card_text(card, "sector"),
        "skepticism": _card_text(card, "skepticism"),
        "platform": _card_text(card, "platform_home"),
    }


def _strongest(
    turns: List[Dict[str, Any]], agents_by_id: Dict[int, Dict[str, Any]]
) -> Optional[Dict[str, Any]]:
    best: Optional[Dict[str, Any]] = None
    best_key: Optional[tuple] = None
    for turn in turns:
        enriched = _enrich(turn, agents_by_id)
        if enriched is None:
            continue
        agent = _agent_for(agents_by_id, turn)
        key = (
            -_as_float(agent.get("influence")),
            enriched["day"],
            _as_int(turn.get("agent_id")),
        )
        if best_key is None or key < best_key:
            best_key = key
            best = enriched
    return best


def _pick_highlights(
    turns: List[Dict[str, Any]],
    agents_by_id: Dict[int, Dict[str, Any]],
    limit: int,
) -> List[Dict[str, Any]]:
    def sort_key(turn: Dict[str, Any]) -> tuple:
        agent = _agent_for(agents_by_id, turn)
        return (
            -_as_float(agent.get("influence")),
            _as_int(turn.get("day")),
            _as_int(turn.get("agent_id")),
        )

    picked: List[Dict[str, Any]] = []
    seen_agents: set = set()
    seen_texts: set = set()
    for turn in sorted(turns, key=sort_key):
        if len(picked) >= limit:
            break
        agent_id = turn.get("agent_id")
        if isinstance(agent_id, int) and agent_id in seen_agents:
            continue
        enriched = _enrich(turn, agents_by_id)
        if enriched is None:
            continue
        if enriched["text"] in seen_texts:
            continue
        if isinstance(agent_id, int):
            seen_agents.add(agent_id)
        seen_texts.add(enriched["text"])
        picked.append(enriched)
    picked.sort(key=lambda item: (item["day"], item["archetype"], item["text"]))
    return picked


def _highlights(
    turns: List[Dict[str, Any]], agents_by_id: Dict[int, Dict[str, Any]]
) -> Dict[str, List[Dict[str, Any]]]:
    share_turns = [t for t in turns if t.get("action") == "share"]
    pushback_turns = [t for t in turns if t.get("action") == "pushback"]
    return {
        "shares": _pick_highlights(share_turns, agents_by_id, 6),
        "pushback": _pick_highlights(pushback_turns, agents_by_id, 4),
    }
