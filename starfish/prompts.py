"""Prompt construction for Starfish by TAHRU."""
from __future__ import annotations

import json
from collections import Counter
from dataclasses import asdict, is_dataclass

from .packs import PackDefinition, get_pack, resolve_curve_label
from .personas import Agent
from .reach import parse_reach


_LONG_TEXT_FIELDS = {
    "readme",
    "idea",
}

_FIELD_LABELS = {
    "repo_url": "Repository URL",
}


class PackPrompts:
    """Interface for pack-specific prompt construction."""

    pack: PackDefinition

    def batch_messages(
        self,
        inputs: dict,
        day: int,
        batch: list[Agent],
        state: dict,
    ) -> list[dict[str, str]]:
        raise NotImplementedError

    def synthesis_messages(
        self,
        inputs: dict,
        curve: tuple[tuple[int, int], ...],
        day_summaries: list[dict],
    ) -> list[dict[str, str]]:
        raise NotImplementedError

    def audience_messages(self, inputs: dict) -> list[dict[str, str]]:
        """Job 049: estimate this launch's reachable audience.

        Generic across packs: the launch's own inputs are rendered the
        same way the batch prompt renders them, and the model sizes
        the pond — how many people could plausibly encounter this
        launch in its first week — not the catch.

        Job 050: when the launcher entered their current reach, the
        same single call also judges, per channel, what share of that
        existing audience actually lives in this launch's realm and
        language set (the fit share), and what share of the fitted
        base plausibly acts in week one (the activation rate). With no
        reach entered, the messages are exactly the Job 049 ones.
        """
        rendered_inputs = _render_inputs(self.pack, inputs)
        reach = parse_reach(inputs)
        if not reach["has_reach"]:
            return [
                {
                    "role": "system",
                    "content": (
                        "You are STARFISH_AUDIENCE, a launch-reach estimator "
                        "from Starfish by TAHRU.\n"
                        f"Pack: {self.pack.display_name}\n"
                        f"Scenario: {self.pack.description}\n"
                        "Estimate the reachable audience for this launch: the "
                        "total number of people who could plausibly encounter "
                        "it during its first week, given what it is, the size "
                        "of its niche, and where it launches. This is the size "
                        "of the pond, not the catch: most of these people will "
                        "never act on it. A niche tool for a small professional "
                        "community is in the thousands; a mainstream consumer "
                        "launch can reach millions. Be realistic, not generous.\n"
                        "Reply with ONLY the JSON schema:\n"
                        '{"reachable_audience": int between 1000 and 5000000}'
                    ),
                },
                {"role": "user", "content": rendered_inputs},
            ]

        reach_json = json.dumps(
            {"channels": reach["channels"], "languages": reach["languages"]},
            sort_keys=True,
        )
        return [
            {
                "role": "system",
                "content": (
                    "You are STARFISH_AUDIENCE, a launch-reach estimator "
                    "from Starfish by TAHRU.\n"
                    f"Pack: {self.pack.display_name}\n"
                    f"Scenario: {self.pack.description}\n"
                    "Estimate the reachable audience for this launch: the "
                    "total number of people who could plausibly encounter "
                    "it during its first week, given what it is, the size "
                    "of its niche, and where it launches. This is the size "
                    "of the pond, not the catch: most of these people will "
                    "never act on it. A niche tool for a small professional "
                    "community is in the thousands; a mainstream consumer "
                    "launch can reach millions. Be realistic, not generous.\n"
                    "STARFISH_REACH: the launcher also reported the "
                    "audience they already have, per channel, and the "
                    "languages the launch itself is in. That existing "
                    "audience is the base the launch starts from: take it "
                    "as the floor of the pond, not the ceiling. For each "
                    "channel, judge the fit share between 0 and 1: how "
                    "much of that channel's audience actually lives in "
                    "this launch's realm and in one of the launch's "
                    "languages. An audience in another world, or in a "
                    "language the launch is not in, fits near zero; "
                    "adding a launch language opens the slice of the "
                    "base that lives in that language. Also judge the "
                    "base activation rate between 0.01 and 0.30: the "
                    "share of the fitted base that plausibly acts during "
                    "the first week.\n"
                    f"Launcher reach (JSON): {reach_json}\n"
                    "Reply with ONLY the JSON schema:\n"
                    '{"reachable_audience": int between 1000 and 5000000, '
                    '"channel_fits": {"<channel>": number between 0 and 1, '
                    'one entry per channel above}, '
                    '"base_activation_rate": number between 0.01 and 0.30}'
                ),
            },
            {"role": "user", "content": rendered_inputs},
        ]

    @property
    def spread_actions(self) -> tuple[str, ...]:
        return self.pack.spread_actions

    def curve_unit_label(self, inputs: dict) -> tuple[str, str]:
        return resolve_curve_label(self.pack, inputs)


class _PromptsForPack(PackPrompts):
    def __init__(self, pack: PackDefinition):
        self.pack = pack

    def batch_messages(
        self,
        inputs: dict,
        day: int,
        batch: list[Agent],
        state: dict,
    ) -> list[dict[str, str]]:
        return [
            {"role": "system", "content": self._batch_system(inputs)},
            {"role": "user", "content": self._batch_user(inputs, day, batch, state)},
        ]

    def synthesis_messages(
        self,
        inputs: dict,
        curve: tuple[tuple[int, int], ...],
        day_summaries: list[dict],
    ) -> list[dict[str, str]]:
        return [
            {"role": "system", "content": self._synthesis_system()},
            {"role": "user", "content": self._synthesis_user(inputs, curve, day_summaries)},
        ]

    def _batch_system(self, inputs: dict) -> str:
        pack = self.pack
        personas = ", ".join(pack.personas)
        comment_action = pack.comment_action

        action_lines = (
            f"primary = {pack.primary_action}\n"
            f"secondary = {pack.secondary_action}\n"
            f"comments = {comment_action}"
        )

        return (
            "You are STARFISH_BATCH, a spread-prediction simulator from Starfish by TAHRU.\n"
            f"Pack: {pack.display_name}\n"
            f"Scenario: {pack.description}\n"
            f"Relevant personas: {personas}\n"
            "Most people ignore most things; actions are earned, not automatic. "
            "Be honest and calibrated: only a fraction of exposed agents will act.\n"
            "Count each exposed agent once, by strongest action only, so "
            "primary + secondary + comments <= exposed.\n"
            f"Action definitions for this pack:\n{action_lines}\n"
            "Reply with ONLY the aggregate JSON schema:\n"
            '{"exposed": int, "primary": int, "secondary": int, "comments": int, '
            '"sentiment": float between -1 and 1, "notable_comment": string}'
        )

    def _batch_user(
        self,
        inputs: dict,
        day: int,
        batch: list[Agent],
        state: dict,
    ) -> str:
        _, label = self.curve_unit_label(inputs)
        rendered_inputs = _render_inputs(self.pack, inputs)

        return (
            f"{rendered_inputs}\n"
            f"Day: {day}\n"
            f"Batch size: {len(batch)}\n"
            f"Roster summary: {_roster_summary(batch)}\n"
            f"Current cumulative primary count ({label}): "
            f"{state.get('cumulative_primary', 0)}\n"
            f"Sentiment trend: {_format_trend(state)}\n"
            "Reply with ONLY the aggregate JSON schema and no markdown: "
            '{"exposed": int, "primary": int, "secondary": int, "comments": int, '
            '"sentiment": float, "notable_comment": string}.'
        )

    def _synthesis_system(self) -> str:
        pack = self.pack
        hook = pack.hook_guidance
        changes = pack.changes_guidance
        killer = pack.killer_guidance

        return (
            "You are STARFISH_SYNTHESIS, a spread-prediction analyst from Starfish by TAHRU.\n"
            f"Pack: {pack.display_name}\n"
            "Given seven days of simulated agent reactions, synthesize the strongest "
            "spread angle and concrete changes.\n"
            f"Hook: the single strongest spread angle for {hook}.\n"
            f"Top changes: exactly three concrete {changes}.\n"
            f"Killer comment: {killer}.\n"
            "Return ONLY a JSON object with exactly these keys: "
            '"hook": str, "top_changes": [exactly 3 strings], "killer_comment": str. '
            "Do not include markdown or extra prose."
        )

    def _synthesis_user(
        self,
        inputs: dict,
        curve: tuple[tuple[int, int], ...],
        day_summaries: list[dict],
    ) -> str:
        unit, label = self.curve_unit_label(inputs)
        rendered_inputs = _render_inputs(self.pack, inputs)

        curve_text = json.dumps(
            [{"day": day, "value": value, "stars": value} for day, value in curve],
            indent=2,
        )
        summaries_text = _jsonable_summaries(day_summaries)

        return (
            f"{rendered_inputs}\n"
            f"Computed cumulative {label} curve (unit: {unit}):\n{curve_text}\n"
            f"Day summaries:\n{summaries_text}\n"
            "Reply with ONLY the JSON object and no markdown: "
            '{"hook": str, "top_changes": [exactly 3 strings], "killer_comment": str}.'
        )


class _GitHubPrompts(_PromptsForPack):
    """Compatibility subclass for the original GitHub-only implementation."""

    def __init__(self):
        super().__init__(get_pack("github"))


def _truncate_text(value: str, limit: int = 6000) -> str:
    return value[:limit]


def _truncate_readme(inputs: dict) -> str:
    """Backward-compatible helper for truncating repository README text."""
    return _truncate_text(str(inputs.get("readme", "")))


def _render_inputs(pack: PackDefinition, inputs: dict) -> str:
    lines: list[str] = []
    for field in pack.input_fields:
        raw = inputs.get(field, "")
        if raw is None:
            raw = ""

        label = _FIELD_LABELS.get(field, field.replace("_", " ").title())
        if field in _LONG_TEXT_FIELDS:
            truncated = _truncate_text(str(raw), 6000)
            lines.append(f"{label} (truncated to 6000 characters):\n{truncated}")
        else:
            lines.append(f"{label}: {raw}")

    return "\n".join(lines)


def _roster_summary(batch: list[Agent]) -> str:
    if not batch:
        return "archetype counts (empty); mean stance 0.000"

    counts = Counter(agent.archetype for agent in batch)
    count_text = ", ".join(
        f"{name}: {count}" for name, count in sorted(counts.items())
    )
    mean_stance = sum(agent.stance for agent in batch) / len(batch)
    return f"archetype counts ({count_text}); mean stance {mean_stance:.3f}"


def _format_trend(state: dict) -> str:
    trend = state.get("sentiment_trend", [])
    if not trend:
        return "(empty)"
    return ", ".join(f"{float(value):.3f}" for value in trend)


def _jsonable_summaries(day_summaries: list[dict]) -> str:
    converted = []
    for summary in day_summaries:
        if is_dataclass(summary):
            summary = asdict(summary)
        converted.append(summary)
    return json.dumps(converted, indent=2)


def get_pack_prompts(slug: str) -> PackPrompts:
    """Return the prompt implementation for a registered pack."""
    pack = get_pack(slug)  # raises ValueError for unknown slugs

    if slug == "github":
        return _GitHubPrompts()

    return _PromptsForPack(pack)
