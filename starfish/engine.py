import dataclasses
from dataclasses import dataclass, field
from typing import Any

from .config import DEFAULT_MODELS, VALID_AGENT_COUNTS, StarfishConfig
from .packs import get_pack
from .personas import build_roster
from .prompts import get_pack_prompts
from .providers import MockChatClient, OpenAICompatibleClient
from .simulation import SimulationBudget, aggregate_curve, run_days, synthesize
from .transcript import build_transcript
from .vault_client import ScoreRequest, resolve_convergence_score


@dataclass(frozen=True)
class SimulationResult:
    pack_slug: str
    agent_count: int
    status: str
    curve: tuple[tuple[int, int], ...]
    hook: str
    top_changes: tuple[str, ...]
    killer_comment: str
    usage: dict = field(default_factory=dict)
    seed: int = 42
    metadata: dict = field(default_factory=dict)
    transcript: dict = field(default_factory=dict)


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


_SECTOR_KEYWORDS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("cars", ("car ", "cars", "truck", "vehicle", "auto repair", "mechanic")),
    ("health", ("health", "clinic", "doctor", "fitness", "wellness", "dental")),
    ("money", ("finance", "invest", "bank", "loan", "insurance", "budget")),
    ("food", ("food", "restaurant", "recipe", "coffee", "bakery", "meal")),
    ("music", ("music", "song", "album", "band", "concert", "guitar")),
    ("sports", ("sport", "football", "basketball", "soccer", "athlete", "gym")),
    ("faith", ("church", "faith", "ministry", "pastor", "worship")),
    ("family", ("family", "kids", "parent", "baby", "school", "children")),
    ("business", ("business", "startup", "customers", "sales", "marketing")),
    ("tech", ("software", "developer", "github", "api", "app ", "code")),
)


def _sector_from_inputs(inputs: dict) -> str | None:
    """Pick a sector label from input text, or None for the pack default."""
    text = " ".join(str(value) for value in inputs.values()).lower()
    best: str | None = None
    best_hits = 0
    for sector, keywords in _SECTOR_KEYWORDS:
        hits = sum(1 for keyword in keywords if keyword in text)
        if hits > best_hits:
            best, best_hits = sector, hits
    return best

def _resolve_spread_actions(prompts: Any) -> list[str]:
    """Return the pack's viral action vocabulary as a list."""
    actions = getattr(prompts, "spread_actions", [])
    if callable(actions):
        actions = actions()
    if isinstance(actions, (list, tuple)):
        return list(actions)
    return []


def run_simulation(
    pack_slug: str,
    inputs: dict,
    agent_count: int,
    config: StarfishConfig,
    client: Any = None,
    seed: int = 42,
    budget: SimulationBudget | None = None,
    reachable_audience: int = 10000,
    vault_client: Any = None,
) -> SimulationResult:
    """Run a viral-prediction simulation for a supported Starfish pack.

    Validates the requested pack and agent count, builds a deterministic
    agent roster, simulates seven days of batched provider reactions,
    aggregates the cumulative primary-action curve, and synthesizes the
    final report. Provider calls are made through an OpenAI-compatible
    client unless a custom or mock client is supplied.

    After the curve and metadata are built, the function resolves a
    vault convergence score for the run. When no vault client or vault
    environment is configured, the open local basic label is merged into
    result metadata so the run is always labeled.

    The result metadata carries the pack-specific curve unit, curve label,
    and viral action vocabulary so callers never have to guess.
    """
    pack = get_pack(pack_slug)

    if agent_count not in VALID_AGENT_COUNTS:
        raise ValueError(f"agent_count must be one of {VALID_AGENT_COUNTS}, got {agent_count}")

    prompts = get_pack_prompts(pack_slug)
    roster = build_roster(pack, agent_count, seed, sector=_sector_from_inputs(inputs))

    if client is None:
        client = OpenAICompatibleClient(config)

    if budget is None:
        budget = SimulationBudget()

    transcript_turns: list = []
    day_summaries, tracker = run_days(
        client,
        prompts,
        inputs,
        roster,
        budget,
        transcript_turns=transcript_turns,
        seed=seed,
    )
    curve = aggregate_curve(day_summaries, agent_count, reachable_audience)
    synth = synthesize(client, prompts, inputs, curve, day_summaries, tracker, budget)

    is_mock = bool(getattr(client, "is_mock", False)) or isinstance(client, MockChatClient)
    resolved_model = "mock" if is_mock else config.model or DEFAULT_MODELS.get(config.provider, "")

    curve_unit, curve_label = prompts.curve_unit_label(inputs)
    spread_actions = _resolve_spread_actions(prompts)

    metadata = {
        "provider": config.provider,
        "model": resolved_model,
        "reachable_audience": reachable_audience,
        "days": 7,
        "day_summaries": [dataclasses.asdict(summary) for summary in day_summaries],
        "curve_unit": curve_unit,
        "curve_label": curve_label,
        "spread_actions": spread_actions,
    }

    score_request = ScoreRequest(
        pack_slug=pack_slug,
        agent_count=agent_count,
        curve=curve,
        day_summaries=tuple(metadata["day_summaries"]),
        reachable_audience=reachable_audience,
        seed=seed,
    )
    convergence = resolve_convergence_score(score_request, client=vault_client)
    metadata.update(convergence.as_metadata())

    stamp = "DEMO" if is_mock else str(
        metadata.get("convergence_stamp")
        or metadata.get("stamp")
        or metadata.get("convergence_source")
        or metadata.get("source")
        or "LOCAL BASIC"
    )

    transcript = build_transcript(roster, transcript_turns, day_summaries, stamp)

    metadata["transcript"] = transcript
    metadata["agent_layers"] = {
        "sector": sum(1 for agent in roster if _agent_layer(agent) == "sector"),
        "general": sum(1 for agent in roster if _agent_layer(agent) != "sector"),
    }

    return SimulationResult(
        pack_slug=pack_slug,
        agent_count=agent_count,
        status="done",
        curve=curve,
        hook=synth["hook"],
        top_changes=tuple(synth["top_changes"]),
        killer_comment=synth["killer_comment"],
        usage=tracker.as_dict(),
        seed=seed,
        metadata=metadata,
        transcript=transcript,
    )
