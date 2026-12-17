import dataclasses
import json
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class Turn:
    day: int
    agent_id: int
    archetype: str
    layer: str
    action: str
    text: str

    def as_dict(self) -> dict:
        return {
            "day": self.day,
            "agent_id": self.agent_id,
            "archetype": self.archetype,
            "layer": self.layer,
            "action": self.action,
            "text": self.text,
        }


def _agent_layer(agent: Any) -> str:
    card = getattr(agent, "card", None)
    if card is not None:
        layer = getattr(card, "layer", None)
        if isinstance(layer, str) and layer:
            return layer

    layer = getattr(agent, "layer", None)
    if isinstance(layer, str) and layer:
        return layer

    return "general"


def _agent_card_value(agent: Any, field: str, default: str = "") -> str:
    card = getattr(agent, "card", None)
    value = getattr(card, field, None) if card is not None else None
    if not isinstance(value, str) or not value.strip():
        return default
    return value.strip()


def _is_pushback_preferred(agent: Any) -> bool:
    card = getattr(agent, "card", None)
    skepticism = getattr(card, "skepticism", "") if card is not None else ""
    if skepticism in {"skeptical", "hostile"}:
        return True

    stance = getattr(agent, "stance", 0)
    return stance < 0


def _make_text(action: str, agent: Any, rng: random.Random) -> str:
    trigger = _agent_card_value(agent, "trigger", "what I track")
    temperament = _agent_card_value(agent, "temperament", "instinct")
    sector_knowledge = _agent_card_value(agent, "sector_knowledge", "the local market")

    if action == "share":
        options = [
            f"I'm passing this along because {trigger}.",
            f"Sharing this with my people. {sector_knowledge}.",
            f"This caught my eye. {temperament} says share it.",
        ]
        return rng.choice(options)

    if action == "comment":
        options = [
            f"Adding my two cents: {sector_knowledge}.",
            f"I'd say {temperament} shapes how people will take this.",
            f"Worth tracking. {trigger} usually gets attention.",
        ]
        return rng.choice(options)

    if action == "pushback":
        options = [
            f"Not so fast. My experience with {trigger} makes me cautious.",
            f"I'm skeptical. {sector_knowledge} often punishes early excitement.",
            f"Pushback from me on this one. {temperament} says wait.",
        ]
        return rng.choice(options)

    return ""


def turns_for_batch(day: int, batch: list, reaction: dict, seed: int = 42) -> list[Turn]:
    """Derive deterministic per-agent turns from a batch reaction.

    Primary and secondary agents are assigned `share`. The `comments` count
    chooses commenters by activity. A pushback target is derived from
    sentiment, but only agents with a skeptical/hostile card or negative
    stance can be assigned `pushback`. If fewer preferred agents are
    available than the pushback target, the remaining selected commenters
    stay `comment`. Remaining agents are `ignore`.

    Text/jitter randomness is seeded from ``seed``, ``day``, and the first
    agent id in the batch.
    """
    if not batch:
        return []

    batch_size = len(batch)
    exposed = max(0, min(batch_size, int(reaction.get("exposed", 0) or 0)))
    primary = max(0, min(exposed, int(reaction.get("primary", 0) or 0)))
    secondary = max(0, min(exposed - primary, int(reaction.get("secondary", 0) or 0)))
    comments = max(0, min(exposed - primary - secondary, int(reaction.get("comments", 0) or 0)))

    share_count = min(exposed, primary + secondary)
    comments = min(exposed - share_count, comments)

    sentiment = float(reaction.get("sentiment", 0.0) or 0.0)
    notable_comment = str(reaction.get("notable_comment", "") or "").strip()

    rng = random.Random(f"{seed}:{day}:{batch[0].id}")

    scored = []
    for idx, agent in enumerate(batch):
        jitter = rng.uniform(-0.1, 0.1)
        score = agent.stance + agent.activity + agent.influence + jitter
        scored.append((score, idx, agent))

    scored.sort(key=lambda item: item[0], reverse=True)

    selected_share_entries = scored[:share_count]
    selected_share_idx = {idx for _, idx, _ in selected_share_entries}

    remaining_indices = [idx for idx in range(batch_size) if idx not in selected_share_idx]
    comment_pool = []
    for idx in remaining_indices:
        jitter = rng.uniform(-0.1, 0.1)
        score = batch[idx].activity + jitter
        comment_pool.append((score, idx, batch[idx]))

    comment_pool.sort(key=lambda item: item[0], reverse=True)
    selected_comment_entries = comment_pool[:comments]
    selected_comment_idx = {idx for _, idx, _ in selected_comment_entries}

    pushback_ratio = 0.25 if sentiment >= 0 else min(0.75, 0.35 + abs(sentiment) * 0.5)
    pushback_count = int(round(pushback_ratio * len(selected_comment_entries)))
    pushback_count = max(0, min(pushback_count, len(selected_comment_entries)))

    preferred = []
    for _, idx, agent in selected_comment_entries:
        if _is_pushback_preferred(agent):
            preferred.append((agent.activity, idx, agent))

    preferred.sort(key=lambda item: item[0], reverse=True)
    pushback_count = min(pushback_count, len(preferred))
    pushback_idx = {idx for _, idx, _ in preferred[:pushback_count]}

    action_by_idx: dict[int, str] = {}
    for idx in selected_share_idx:
        action_by_idx[idx] = "share"
    for _, idx, _ in selected_comment_entries:
        action_by_idx[idx] = "pushback" if idx in pushback_idx else "comment"

    turns = []
    for idx, agent in enumerate(batch):
        action = action_by_idx.get(idx, "ignore")
        text = _make_text(action, agent, rng) if action in {"share", "comment", "pushback"} else ""
        turns.append(
            Turn(
                day=day,
                agent_id=agent.id,
                archetype=agent.archetype,
                layer=_agent_layer(agent),
                action=action,
                text=text,
            )
        )

    if notable_comment:
        for i, turn in enumerate(turns):
            if turn.action in {"comment", "pushback"}:
                turns[i] = dataclasses.replace(turn, text=notable_comment)
                break

    return turns


def build_transcript(
    roster: list,
    turns: list[Turn],
    day_summaries: list,
    stamp: str,
) -> dict:
    agents = []
    for agent in roster:
        card_obj = getattr(agent, "card", None)
        card = None
        if card_obj is not None:
            as_dict = getattr(card_obj, "as_dict", None)
            if callable(as_dict):
                card = as_dict()
            elif isinstance(card_obj, dict):
                card = card_obj

        agents.append(
            {
                "id": agent.id,
                "archetype": agent.archetype,
                "stance": agent.stance,
                "influence": agent.influence,
                "activity": agent.activity,
                "card": card,
            }
        )

    day_summary_dicts = []
    for summary in day_summaries:
        if hasattr(summary, "__dataclass_fields__"):
            summary_dict = dataclasses.asdict(summary)
            summary_dict["notable_comments"] = list(
                summary_dict.get("notable_comments") or []
            )
            day_summary_dicts.append(summary_dict)
        elif isinstance(summary, dict):
            day_summary_dicts.append(summary)
        else:
            day_summary_dicts.append(summary)

    return {
        "stamp": stamp,
        "note": "Per-agent turns derived deterministically from batch reactions; notable comments are model output.",
        "agents": agents,
        "turns": [turn.as_dict() for turn in turns],
        "day_summaries": day_summary_dicts,
    }


def save_transcript_json(transcript: dict, path: str) -> str:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("w", encoding="utf-8") as f:
        json.dump(transcript, f, ensure_ascii=False, indent=2)
    return str(destination)


def load_transcript_json(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)
