"""Agent roster construction for Starfish by TAHRU."""
from __future__ import annotations

import hashlib
import random
from dataclasses import dataclass, field
from typing import Optional

from .packs import PackDefinition


_DAY_GENERAL_SHARE = {
    1: 0.15,
    2: 0.22,
    3: 0.31,
    4: 0.42,
    5: 0.55,
    6: 0.62,
    7: 0.65,
}

_ADULT_AGE_BANDS = ("18-24", "25-34", "35-44", "45-54", "55-64", "65+")
_ADULT_AGE_WEIGHTS = (0.16, 0.25, 0.20, 0.16, 0.13, 0.10)

_GENERAL_GENDER_WEIGHTS = {"female": 0.50, "male": 0.46, "nonbinary": 0.04}

_INCOME_BANDS = (
    "under $30k",
    "$30k-$60k",
    "$60k-$100k",
    "$100k-$150k",
    "$150k+",
)

_GENERAL_OCCUPATIONS = (
    "retail worker",
    "teacher",
    "nurse",
    "student",
    "delivery driver",
    "office administrator",
    "freelancer",
    "stay-at-home parent",
    "construction worker",
    "barista",
)

_LOCATION_LANGUAGE_POOL = (
    ("United States · Northeast · large city · urban", "English · US Northeast urban culture"),
    ("United States · West Coast · large city · urban", "English · US West Coast tech culture"),
    ("United States · Midwest · medium city · suburban", "English · US Midwest culture"),
    ("United States · South · small town · rural", "English · US Southern culture"),
    ("United Kingdom · London · large city · urban", "English · UK urban culture"),
    ("United Kingdom · North West · medium city · urban", "English · UK regional culture"),
    ("Canada · Ontario · large city · urban", "English · Canadian urban culture"),
    ("Canada · British Columbia · medium city · urban", "English · Canadian West Coast culture"),
    ("Germany · Berlin · large city · urban", "German · German tech/startup culture"),
    ("Germany · Bavaria · medium city · urban", "German · German regional culture"),
    ("India · Karnataka · large city · urban", "English · Indian tech/startup culture"),
    ("India · Maharashtra · large city · urban", "Marathi/Hindi · Indian urban culture"),
    ("Brazil · São Paulo · large city · urban", "Portuguese · Brazilian social media culture"),
    ("Mexico · Mexico City · large city · urban", "Spanish · Mexican urban culture"),
    ("Spain · Madrid · large city · urban", "Spanish · Spanish urban culture"),
    ("France · Île-de-France · large city · urban", "French · French urban culture"),
    ("Japan · Tokyo · large city · urban", "Japanese · Japanese urban/tech culture"),
    ("Australia · New South Wales · large city · urban", "English · Australian culture"),
    ("Nigeria · Lagos · large city · urban", "English · Nigerian urban culture"),
    ("Philippines · Metro Manila · large city · urban", "Filipino/English · Filipino urban culture"),
    ("Indonesia · Jakarta · large city · urban", "Bahasa Indonesia · Indonesian urban culture"),
)

_GENERAL_PLATFORM_HOMES = ("TikTok", "Instagram", "YouTube", "Facebook", "X", "Reddit", "offline")

_GENERAL_TRIGGER_PAIRS = (
    ("it feels like news from a friend", "it feels pushed by a brand"),
    ("it is easy to explain at dinner", "it asks for too much too soon"),
    ("it gives a useful tip", "it looks like engagement bait"),
)


@dataclass(frozen=True)
class PersonaProfile:
    """A persona profile used to construct sector-layer cards."""

    sector: str = "general public"
    adult_only: bool = False
    age_bands: tuple | None = None
    age_weights: tuple | None = None
    gender_weights: dict = field(default_factory=lambda: dict(_GENERAL_GENDER_WEIGHTS))
    occupations: tuple = _GENERAL_OCCUPATIONS
    platforms: tuple = _GENERAL_PLATFORM_HOMES
    triggers: tuple = _GENERAL_TRIGGER_PAIRS
    money_weights: tuple = (0.29, 0.35, 0.16, 0.20)


PERSONA_PROFILES = {
    "github": PersonaProfile(
        sector="technology",
        adult_only=True,
        gender_weights={"female": 0.27, "male": 0.70, "nonbinary": 0.03},
        occupations=(
            "open source maintainer",
            "software developer",
            "developer advocate",
            "student developer",
            "platform engineer",
        ),
        platforms=(
            "GitHub",
            "Hacker News",
            "X",
            "Stack Overflow",
            "Reddit",
            "Discord",
            "offline meetups",
        ),
        triggers=(
            ("a repo makes a painful workflow easy", "the README overpromises"),
            ("a tool respects developer time", "it looks abandoned or half-built"),
            ("the code is useful in a real project", "the issue thread hides critical bugs"),
        ),
        money_weights=(0.35, 0.35, 0.15, 0.15),
    )
}


def register_persona_profile(slug: str, profile: PersonaProfile) -> None:
    """Register a persona profile for a pack slug."""
    PERSONA_PROFILES[slug] = profile


def _profile_for(slug: str) -> PersonaProfile:
    """Return the registered profile for ``slug`` or a default profile."""
    return PERSONA_PROFILES.get(slug, PersonaProfile())


@dataclass(frozen=True)
class AgentCard:
    """Fifteen-dimension agent card plus a one-line grounded backstory."""

    layer: str
    sector: str
    age_band: str
    gender: str
    occupation_income: str
    location: str
    language_culture: str
    sector_knowledge: str
    skepticism: str
    sharing_behavior: str
    platform_home: str
    money_behavior: str
    influence_level: str
    temperament: str
    trigger: str
    backstory: str

    def as_dict(self) -> dict[str, str]:
        """Return the card as a JSON-ready dictionary."""
        return {
            "layer": self.layer,
            "sector": self.sector,
            "age_band": self.age_band,
            "gender": self.gender,
            "occupation_income": self.occupation_income,
            "location": self.location,
            "language_culture": self.language_culture,
            "sector_knowledge": self.sector_knowledge,
            "skepticism": self.skepticism,
            "sharing_behavior": self.sharing_behavior,
            "platform_home": self.platform_home,
            "money_behavior": self.money_behavior,
            "influence_level": self.influence_level,
            "temperament": self.temperament,
            "trigger": self.trigger,
            "backstory": self.backstory,
        }


@dataclass(frozen=True)
class Agent:
    """A simulated agent in a roster."""

    id: int
    archetype: str
    stance: float
    influence: float
    activity: float
    card: Optional[AgentCard] = None

    def as_dict(self) -> dict:
        """Return the agent as a JSON-ready dictionary."""
        result = {
            "id": self.id,
            "archetype": self.archetype,
            "stance": self.stance,
            "influence": self.influence,
            "activity": self.activity,
            "card": self.card.as_dict() if self.card else None,
        }
        return result


_ARCHETYPE_STANCE_MEAN: dict[str, float] = {
    "maintainers": 0.3,
    "skeptics": -0.4,
    "junior developers": 0.35,
    "ctos": 0.1,
    "hacker news commenters": -0.05,
}

_ARCHETYPE_STANCE_SIGMA: dict[str, float] = {
    "maintainers": 0.15,
    "skeptics": 0.2,
    "junior developers": 0.2,
    "ctos": 0.15,
    "hacker news commenters": 0.1,
}


def _clamp(value: float, low: float, high: float) -> float:
    return min(high, max(low, value))


def _stance_params(archetype: str) -> tuple[float, float]:
    normalized = archetype.strip().lower()
    return (
        _ARCHETYPE_STANCE_MEAN.get(normalized, 0.0),
        _ARCHETYPE_STANCE_SIGMA.get(normalized, 0.1),
    )


def _build_layer_flags(agent_count: int, seed: int) -> list[str]:
    """Return deterministic layer flags with roughly 55% sector agents."""
    if agent_count == 1:
        return ["sector"]

    layer_rng = random.Random(f"{seed}:layers")
    target_sector = int(round(agent_count * 0.55))
    max_jitter = max(1, int(agent_count * 0.10))
    jitter = layer_rng.randint(-max_jitter, max_jitter)
    sector_count = max(1, min(agent_count - 1, target_sector + jitter))
    sector_ids = set(layer_rng.sample(range(agent_count), sector_count))
    return ["sector" if index in sector_ids else "general" for index in range(agent_count)]


def _pick_age_band(profile: PersonaProfile, adults_only: bool, card_rng: random.Random) -> str:
    if adults_only:
        return card_rng.choices(_ADULT_AGE_BANDS, weights=_ADULT_AGE_WEIGHTS, k=1)[0]
    if profile.age_bands is not None:
        return card_rng.choices(profile.age_bands, weights=profile.age_weights, k=1)[0]
    return card_rng.choices(_ADULT_AGE_BANDS, weights=_ADULT_AGE_WEIGHTS, k=1)[0]


def _pick_gender(profile: PersonaProfile, layer: str, card_rng: random.Random) -> str:
    if layer == "general":
        weights = _GENERAL_GENDER_WEIGHTS
    else:
        weights = profile.gender_weights
    options = ("female", "male", "nonbinary")
    return card_rng.choices(
        options,
        weights=[weights["female"], weights["male"], weights["nonbinary"]],
        k=1,
    )[0]


def _pick_occupation_income(profile: PersonaProfile, layer: str, card_rng: random.Random) -> str:
    if layer == "sector":
        occupations = profile.occupations
    else:
        occupations = _GENERAL_OCCUPATIONS
    occupation = card_rng.choice(occupations)
    income = card_rng.choice(_INCOME_BANDS)
    return f"{occupation} · {income}"


def _pick_location_language(card_rng: random.Random) -> tuple[str, str]:
    return card_rng.choice(_LOCATION_LANGUAGE_POOL)


def _pick_sector_knowledge(layer: str, card_rng: random.Random) -> str:
    if layer == "sector":
        return card_rng.choices(
            ("expert", "working", "curious"),
            weights=(0.20, 0.45, 0.35),
            k=1,
        )[0]
    return card_rng.choices(
        ("curious", "none"),
        weights=(0.45, 0.55),
        k=1,
    )[0]


def _pick_skepticism(stance: float, card_rng: random.Random) -> str:
    if stance >= 0.25:
        return card_rng.choices(
            ("believer", "open", "skeptical", "hostile"),
            weights=(0.50, 0.35, 0.10, 0.05),
            k=1,
        )[0]
    if stance <= -0.25:
        return card_rng.choices(
            ("skeptical", "hostile", "open", "believer"),
            weights=(0.55, 0.20, 0.20, 0.05),
            k=1,
        )[0]
    return card_rng.choices(
        ("open", "skeptical", "believer", "hostile"),
        weights=(0.40, 0.35, 0.15, 0.10),
        k=1,
    )[0]


def _pick_sharing_behavior(activity: float) -> str:
    if activity < 0.20:
        return "lurker"
    if activity < 0.45:
        return "liker"
    if activity < 0.70:
        return "commenter"
    if activity < 0.85:
        return "sharer"
    return "creator"


def _pick_influence_level(influence: float) -> str:
    if influence < 0.40:
        return "nobody"
    if influence < 1.00:
        return "small circle"
    if influence < 2.00:
        return "community voice"
    return "big account"


def _pick_temperament(skepticism: str, card_rng: random.Random) -> str:
    if skepticism == "hostile":
        return card_rng.choices(
            ("contrarian", "troll", "peacemaker", "measured", "hype"),
            weights=(0.40, 0.35, 0.10, 0.10, 0.05),
            k=1,
        )[0]
    if skepticism == "skeptical":
        return card_rng.choices(
            ("contrarian", "measured", "peacemaker", "troll", "hype"),
            weights=(0.35, 0.30, 0.15, 0.15, 0.05),
            k=1,
        )[0]
    if skepticism == "believer":
        return card_rng.choices(
            ("hype", "peacemaker", "measured", "contrarian", "troll"),
            weights=(0.40, 0.30, 0.20, 0.05, 0.05),
            k=1,
        )[0]
    return card_rng.choices(
        ("measured", "peacemaker", "hype", "contrarian", "troll"),
        weights=(0.40, 0.30, 0.15, 0.10, 0.05),
        k=1,
    )[0]


def _pick_money_behavior(profile: PersonaProfile, layer: str, card_rng: random.Random) -> str:
    if layer == "general":
        weights = (0.45, 0.35, 0.10, 0.10)
    else:
        weights = profile.money_weights
    options = ("free only", "pays for value", "early-adopter spender", "price killer")
    return card_rng.choices(options, weights=weights, k=1)[0]


def _pick_platform_home(profile: PersonaProfile, layer: str, card_rng: random.Random) -> str:
    if layer == "general":
        return card_rng.choice(_GENERAL_PLATFORM_HOMES)
    options = profile.platforms
    return card_rng.choice(options)


def _pick_trigger(profile: PersonaProfile, layer: str, card_rng: random.Random) -> str:
    if layer == "general":
        share, kill = card_rng.choice(_GENERAL_TRIGGER_PAIRS)
    else:
        share, kill = card_rng.choice(profile.triggers)
    return f"shares when {share}; kills it when {kill}"


def _age_label(age_band: str) -> str:
    if age_band == "kids":
        return "A kid"
    if age_band == "teens":
        return "A teen"
    if age_band == "18-24":
        return "An 18-24-year-old"
    if age_band == "65+":
        return "A 65-or-over"
    return f"A {age_band}-year-old"


def _build_backstory(card: AgentCard) -> str:
    occupation = card.occupation_income.split(" · ")[0]
    age_label = _age_label(card.age_band)

    if card.sector == "general public":
        if card.sector_knowledge == "none":
            knowledge_part = "no sector background"
        else:
            knowledge_part = "curious about the topic"
    elif card.sector_knowledge == "expert":
        knowledge_part = f"expert in {card.sector}"
    elif card.sector_knowledge == "working":
        knowledge_part = f"works in {card.sector}"
    elif card.sector_knowledge == "curious":
        knowledge_part = f"curious about {card.sector}"
    else:
        knowledge_part = f"no background in {card.sector}"

    return (
        f"{age_label} {occupation} based in {card.location}, "
        f"{knowledge_part}, with a {card.temperament} temperament."
    )


def _interleave_layer_lists(
    sector_agents: list[Agent],
    general_agents: list[Agent],
) -> list[Agent]:
    """Interleave two deterministic layer lists proportionally."""
    if not sector_agents:
        return list(general_agents)
    if not general_agents:
        return list(sector_agents)

    sector_count = len(sector_agents)
    general_count = len(general_agents)
    total = sector_count + general_count

    result: list[Agent] = []
    s = 0
    g = 0

    for i in range(total):
        if g >= general_count:
            result.append(sector_agents[s])
            s += 1
            continue
        if s >= sector_count:
            result.append(general_agents[g])
            g += 1
            continue

        next_general = round((g + 0.5) * total / general_count)
        if i == next_general:
            result.append(general_agents[g])
            g += 1
        else:
            result.append(sector_agents[s])
            s += 1

    result.extend(general_agents[g:])
    result.extend(sector_agents[s:])
    return result


def build_roster(
    pack: PackDefinition,
    agent_count: int,
    seed: int = 42,
    adults_only: Optional[bool] = None,
    sector: Optional[str] = None,
) -> list[Agent]:
    """Build a deterministic simulated-community roster.

    Archetype assignment is intentionally not perfectly uniform. The seeded
    RNG creates small per-archetype weight variation, so every run with the
    same seed and pack produces the same realistic community mix.

    When ``sector`` is supplied, sector-layer cards use that sector label
    instead of the pack-derived default.
    """
    if agent_count < 1:
        raise ValueError("agent_count must be at least 1")
    if not pack.personas:
        raise ValueError("pack has no personas")

    profile = _profile_for(pack.slug)

    rng = random.Random(seed)
    archetypes = list(pack.personas)

    # Small seeded variation around equal weight.
    weight_by_archetype = {
        archetype: rng.uniform(0.8, 1.2) for archetype in archetypes
    }
    weights = [weight_by_archetype[archetype] for archetype in archetypes]

    layer_flags = _build_layer_flags(agent_count, seed)

    effective_adults_only = bool(adults_only) if adults_only is not None else profile.adult_only
    if profile.adult_only:
        effective_adults_only = True

    roster: list[Agent] = []
    for agent_id in range(agent_count):
        archetype = rng.choices(archetypes, weights=weights, k=1)[0]
        stance_mean, stance_sigma = _stance_params(archetype)
        stance = _clamp(
            rng.gauss(stance_mean, stance_sigma),
            -1.0,
            1.0,
        )

        # Lognormal influence gives a right-skewed distribution: a few
        # high-influence agents and many modest ones.
        influence = rng.lognormvariate(0.0, 0.8)
        if influence <= 0.0:
            influence = 0.01

        # Beta(2, 5) keeps activity in [0, 1] and skews toward lower activity.
        activity = _clamp(rng.betavariate(2.0, 5.0), 0.0, 1.0)

        layer = layer_flags[agent_id]
        card_rng = random.Random(f"{seed}:card:{agent_id}")

        if layer == "sector":
            sector_label = sector if sector is not None else profile.sector
        else:
            sector_label = "general public"

        age_band = _pick_age_band(profile, effective_adults_only, card_rng)
        gender = _pick_gender(profile, layer, card_rng)
        occupation_income = _pick_occupation_income(profile, layer, card_rng)
        location, language_culture = _pick_location_language(card_rng)
        sector_knowledge = _pick_sector_knowledge(layer, card_rng)
        skepticism = _pick_skepticism(stance, card_rng)
        sharing_behavior = _pick_sharing_behavior(activity)
        platform_home = _pick_platform_home(profile, layer, card_rng)
        money_behavior = _pick_money_behavior(profile, layer, card_rng)
        influence_level = _pick_influence_level(influence)
        temperament = _pick_temperament(skepticism, card_rng)
        trigger = _pick_trigger(profile, layer, card_rng)

        card = AgentCard(
            layer=layer,
            sector=sector_label,
            age_band=age_band,
            gender=gender,
            occupation_income=occupation_income,
            location=location,
            language_culture=language_culture,
            sector_knowledge=sector_knowledge,
            skepticism=skepticism,
            sharing_behavior=sharing_behavior,
            platform_home=platform_home,
            money_behavior=money_behavior,
            influence_level=influence_level,
            temperament=temperament,
            trigger=trigger,
            backstory="",
        )
        card = AgentCard(
            layer=card.layer,
            sector=card.sector,
            age_band=card.age_band,
            gender=card.gender,
            occupation_income=card.occupation_income,
            location=card.location,
            language_culture=card.language_culture,
            sector_knowledge=card.sector_knowledge,
            skepticism=card.skepticism,
            sharing_behavior=card.sharing_behavior,
            platform_home=card.platform_home,
            money_behavior=card.money_behavior,
            influence_level=card.influence_level,
            temperament=card.temperament,
            trigger=card.trigger,
            backstory=_build_backstory(card),
        )

        roster.append(
            Agent(
                id=agent_id,
                archetype=archetype,
                stance=stance,
                influence=influence,
                activity=activity,
                card=card,
            )
        )

    return roster


def layer_share_for_day(day: int) -> float:
    """Return the general-layer share target for a launch day.

    Day 1 is sector-heavy; day 7 is general-public-heavy. Values are
    deterministic and monotonic across the seven-day window.
    """
    if day <= 1:
        return _DAY_GENERAL_SHARE[1]
    if day >= 7:
        return _DAY_GENERAL_SHARE[7]
    return _DAY_GENERAL_SHARE[day]


def _agent_layer(agent: Agent) -> str:
    if agent.card is None:
        return "general"
    return agent.card.layer


def _stable_sort_token(seed: int, agent: Agent) -> str:
    raw = f"{seed}:{agent.id}:{_agent_layer(agent)}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def order_roster_for_day(roster: list[Agent], day: int, seed: int = 42) -> list[Agent]:
    """Return a deterministic day order for simulation batching.

    The front of the order tracks ``layer_share_for_day(day)`` using a
    Bresenham-style interleave. Within each layer, agents are stable by a
    seeded hash of id and seed. The returned list contains exactly the agents
    from ``roster``, no duplicates.
    """
    if not roster:
        return []

    if len(roster) == 1:
        return [roster[0]]

    general_share = layer_share_for_day(day)

    sector_agents = sorted(
        [agent for agent in roster if _agent_layer(agent) == "sector"],
        key=lambda agent: _stable_sort_token(seed, agent),
    )
    general_agents = sorted(
        [agent for agent in roster if _agent_layer(agent) == "general"],
        key=lambda agent: _stable_sort_token(seed, agent),
    )

    total = len(roster)
    front_count = total // 2

    front_general_count = round(front_count * general_share)
    front_general_count = max(0, min(front_general_count, front_count, len(general_agents)))
    front_sector_count = front_count - front_general_count

    if front_sector_count > len(sector_agents):
        front_sector_count = len(sector_agents)
        front_general_count = front_count - front_sector_count
        front_general_count = min(front_general_count, len(general_agents))

    front_sector = sector_agents[:front_sector_count]
    front_general = general_agents[:front_general_count]
    rest_sector = sector_agents[front_sector_count:]
    rest_general = general_agents[front_general_count:]

    front = _interleave_layer_lists(front_sector, front_general)
    rest = _interleave_layer_lists(rest_sector, rest_general)

    return front + rest
