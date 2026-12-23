import json
import math
from dataclasses import dataclass
from typing import Any

from .personas import Agent, order_roster_for_day
from .providers import Usage
from .reach import parse_reach
from .transcript import turns_for_batch


@dataclass(frozen=True)
class SimulationBudget:
    max_calls: int = 200
    max_tokens: int = 2_000_000


def default_budget(agent_count: int) -> SimulationBudget:
    """The budget for a run nobody gave an explicit one (Job 059).

    A flat cap silently broke the top of the crowd range: calls grow with
    the crowd (measured ~0.14 provider calls per agent, mock and real
    alike), so a 2,000-agent run needs ~283 calls and died at the flat 200.
    The budget now scales with the crowd it has to serve — a quarter call
    per agent of headroom over the measurement — while the historical
    floors (200 calls, 2,000,000 tokens) keep small runs exactly as they
    were. An explicit budget from a caller still wins, untouched.
    """
    return SimulationBudget(
        max_calls=max(200, (agent_count + 3) // 4),
        max_tokens=max(2_000_000, agent_count * 2_000),
    )


class BudgetExceededError(Exception):
    """Raised when a simulation run exceeds its provider or token budget."""


@dataclass
class UsageTracker:
    calls: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0

    def record(self, usage: Usage) -> None:
        self.calls += 1
        self.prompt_tokens += max(0, usage.prompt_tokens)
        self.completion_tokens += max(0, usage.completion_tokens)
        self.total_tokens += max(0, usage.total_tokens)

    def check(self, budget: SimulationBudget) -> None:
        if self.calls > budget.max_calls:
            raise BudgetExceededError(
                f"Budget exceeded: provider calls {self.calls} exceeds maximum {budget.max_calls}"
            )
        if self.total_tokens > budget.max_tokens:
            raise BudgetExceededError(
                f"Budget exceeded: total tokens {self.total_tokens} exceeds maximum {budget.max_tokens}"
            )

    def as_dict(self) -> dict:
        return {
            "calls": self.calls,
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "total_tokens": self.total_tokens,
        }


@dataclass
class DaySummary:
    day: int
    exposed: int
    primary: int
    secondary: int
    comments: int
    sentiment: float
    notable_comments: tuple[str, ...]


def _coerce_count(value: Any, key: str) -> int:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(
            f"Batch reaction field {key!r} must be a number, got {type(value).__name__}"
        )
    if isinstance(value, float) and not value.is_integer():
        raise ValueError(f"Batch reaction field {key!r} must be an integer, got {value}")
    return int(value)


def _coerce_sentiment(value: Any, key: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(
            f"Batch reaction field {key!r} must be a number, got {type(value).__name__}"
        )
    return float(value)


def _reject_nan_constant(value: str) -> None:
    raise ValueError(f"Invalid JSON number: {value}")


def parse_batch_reaction(content: str, batch_size: int) -> dict:
    """Parse and normalize a generalized batch reaction JSON object.

    The normalized schema is:

    {
        "exposed": int,
        "primary": int,
        "secondary": int,
        "comments": int,
        "sentiment": float -1..1,
        "notable_comment": str
    }

    Each exposed agent is counted once, by strongest action only, so the
    invariant primary + secondary + comments <= exposed is enforced with
    primary kept first, secondary second, and comments last.
    """
    if batch_size < 0:
        raise ValueError("batch_size must be non-negative")

    try:
        data = json.loads(content, parse_constant=_reject_nan_constant)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Batch reaction is not valid JSON: {exc}") from exc

    if not isinstance(data, dict):
        raise ValueError("Batch reaction JSON must be an object")

    required_keys = {
        "exposed",
        "primary",
        "secondary",
        "comments",
        "sentiment",
        "notable_comment",
    }
    missing = required_keys - data.keys()
    if missing:
        raise ValueError(f"Batch reaction JSON missing required keys: {sorted(missing)}")

    exposed = max(0, min(batch_size, _coerce_count(data["exposed"], "exposed")))
    primary = max(0, min(batch_size, _coerce_count(data["primary"], "primary")))
    secondary = max(0, min(batch_size, _coerce_count(data["secondary"], "secondary")))
    comments = max(0, min(batch_size, _coerce_count(data["comments"], "comments")))

    # Enforce aggregate invariant after individual clamping.
    # Keep primary first, then secondary, then comments from remaining exposed.
    primary = min(primary, exposed)
    secondary = min(secondary, exposed - primary)
    comments = min(comments, exposed - primary - secondary)

    sentiment_value = _coerce_sentiment(data["sentiment"], "sentiment")
    if not math.isfinite(sentiment_value):
        raise ValueError("Batch reaction field 'sentiment' must be finite")
    sentiment = max(-1.0, min(1.0, sentiment_value))

    notable_comment = data["notable_comment"]
    if not isinstance(notable_comment, str):
        raise ValueError("Batch reaction field 'notable_comment' must be a string")

    return {
        "exposed": exposed,
        "primary": primary,
        "secondary": secondary,
        "comments": comments,
        "sentiment": sentiment,
        "notable_comment": notable_comment,
    }


AUDIENCE_MIN = 1000
AUDIENCE_MAX = 5_000_000
AUDIENCE_FALLBACK = 10000


def estimate_reachable_audience(client: Any, prompts: Any, inputs: dict) -> tuple[int, str]:
    """Job 049: size this launch's pond with one provider call.

    Returns ``(audience, source)`` where source is ``model_estimate``
    or ``fallback``. Any failure — transport, malformed JSON, a value
    that is not a number — falls back to the historical default; an
    estimate can never crash a run. Valid values are clamped to
    [AUDIENCE_MIN, AUDIENCE_MAX].
    """
    try:
        result = client.complete(prompts.audience_messages(inputs))
        data = json.loads(result.content)
        value = data.get("reachable_audience") if isinstance(data, dict) else None
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return AUDIENCE_FALLBACK, "fallback"
        audience = int(round(float(value)))
        audience = max(AUDIENCE_MIN, min(AUDIENCE_MAX, audience))
        return audience, "model_estimate"
    except Exception:
        return AUDIENCE_FALLBACK, "fallback"


ACTIVATION_MIN = 0.01
ACTIVATION_MAX = 0.30
ACTIVATION_FALLBACK = 0.05


def estimate_launch_reach(client: Any, prompts: Any, inputs: dict) -> dict:
    """Job 050: size the pond and, when reach was entered, fit the base.

    One provider call — the same STARFISH_AUDIENCE call Job 049 makes.
    With no reach entered this returns exactly what
    :func:`estimate_reachable_audience` returns, plus zero base fields,
    and the messages sent are the Job 049 messages unchanged.

    With reach entered, the call also returns per-channel fit shares
    and a base activation rate, parsed independently of the pond: a
    flubbed pond still falls back as before without erasing a usable
    base, and unusable fit data simply means an effective base of
    zero. ``effective_base = sum(count * fit)`` over entered channels;
    a channel the reply does not judge counts as fit 0. An estimate
    can never crash a run.
    """
    reach = parse_reach(inputs)
    estimate = {
        "audience": AUDIENCE_FALLBACK,
        "source": "fallback",
        "effective_base": 0,
        "activation_rate": None,
        "channel_fits": {},
        "reach": reach,
    }
    try:
        result = client.complete(prompts.audience_messages(inputs))
        data = json.loads(result.content)
    except Exception:
        return estimate
    if not isinstance(data, dict):
        return estimate

    value = data.get("reachable_audience")
    if not isinstance(value, bool) and isinstance(value, (int, float)):
        audience = int(round(float(value)))
        estimate["audience"] = max(AUDIENCE_MIN, min(AUDIENCE_MAX, audience))
        estimate["source"] = "model_estimate"

    if not reach["has_reach"]:
        return estimate

    raw_fits = data.get("channel_fits")
    fits: dict[str, float] = {}
    if isinstance(raw_fits, dict):
        for channel in reach["channels"]:
            fit = raw_fits.get(channel)
            if isinstance(fit, bool) or not isinstance(fit, (int, float)):
                fits[channel] = 0.0
            else:
                fits[channel] = max(0.0, min(1.0, float(fit)))
    if fits:
        estimate["channel_fits"] = fits
        estimate["effective_base"] = int(
            round(sum(count * fits[channel] for channel, count in reach["channels"].items()))
        )
        rate = data.get("base_activation_rate")
        if isinstance(rate, bool) or not isinstance(rate, (int, float)):
            estimate["activation_rate"] = ACTIVATION_FALLBACK
        else:
            estimate["activation_rate"] = max(
                ACTIVATION_MIN, min(ACTIVATION_MAX, float(rate))
            )
    return estimate


def aggregate_curve(
    day_summaries: list[DaySummary],
    agent_count: int,
    reachable_audience: int = 10000,
) -> tuple[tuple[int, int], ...]:
    if agent_count <= 0:
        raise ValueError("agent_count must be positive")

    scale = reachable_audience / agent_count
    points: list[tuple[int, int]] = []
    previous = 0

    for target in (1, 3, 7):
        primary = sum(
            summary.primary for summary in day_summaries if summary.day <= target
        )
        value = int(round(primary * scale))
        value = max(previous, value)
        value = min(reachable_audience, value)
        points.append((target, value))
        previous = value

    return tuple(points)


def _check_before_call(tracker: UsageTracker, budget: SimulationBudget) -> None:
    if tracker.calls >= budget.max_calls:
        raise BudgetExceededError(
            f"Budget exceeded: provider calls limit reached before next call "
            f"({tracker.calls} >= {budget.max_calls})"
        )
    if tracker.total_tokens >= budget.max_tokens:
        raise BudgetExceededError(
            f"Budget exceeded: total tokens limit reached before next call "
            f"({tracker.total_tokens} >= {budget.max_tokens})"
        )


def run_days(
    client: Any,
    prompts: Any,
    inputs: dict,
    roster: list[Agent],
    budget: SimulationBudget,
    batch_size: int = 50,
    transcript_turns: list | None = None,
    seed: int = 42,
) -> tuple[list[DaySummary], UsageTracker]:
    if batch_size <= 0:
        raise ValueError("batch_size must be positive")

    tracker = UsageTracker()
    day_summaries: list[DaySummary] = []
    cumulative_primary = 0
    sentiment_trend: list[float] = []

    for day in range(1, 8):
        state = {
            "cumulative_primary": cumulative_primary,
            "sentiment_trend": list(sentiment_trend),
        }

        day_exposed = 0
        day_primary = 0
        day_secondary = 0
        day_comments = 0
        weighted_sentiment = 0.0
        notable_comments: list[str] = []

        ordered_roster = order_roster_for_day(roster, day, seed)

        for start in range(0, len(ordered_roster), batch_size):
            batch = ordered_roster[start : start + batch_size]

            _check_before_call(tracker, budget)
            result = client.complete(prompts.batch_messages(inputs, day, batch, state))

            tracker.record(result.usage)
            tracker.check(budget)

            reaction = parse_batch_reaction(result.content, len(batch))

            if transcript_turns is not None:
                transcript_turns.extend(turns_for_batch(day, batch, reaction, seed))

            exposed = reaction["exposed"]
            day_exposed += exposed
            day_primary += reaction["primary"]
            day_secondary += reaction["secondary"]
            day_comments += reaction["comments"]
            weighted_sentiment += reaction["sentiment"] * exposed

            comment = reaction["notable_comment"].strip()
            if comment:
                notable_comments.append(comment)

        day_sentiment = weighted_sentiment / day_exposed if day_exposed else 0.0

        day_summaries.append(
            DaySummary(
                day=day,
                exposed=day_exposed,
                primary=day_primary,
                secondary=day_secondary,
                comments=day_comments,
                sentiment=day_sentiment,
                notable_comments=tuple(notable_comments),
            )
        )

        cumulative_primary += day_primary
        sentiment_trend.append(day_sentiment)

    return day_summaries, tracker


def synthesize(
    client: Any,
    prompts: Any,
    inputs: dict,
    curve: tuple[tuple[int, int], ...],
    day_summaries: list[DaySummary],
    tracker: UsageTracker,
    budget: SimulationBudget,
) -> dict:
    messages = prompts.synthesis_messages(inputs, curve, day_summaries)

    for attempt in range(2):
        _check_before_call(tracker, budget)
        result = client.complete(messages)
        tracker.record(result.usage)
        tracker.check(budget)

        try:
            data = json.loads(result.content)
            if not isinstance(data, dict):
                raise ValueError("Synthesis JSON must be an object")

            hook = data.get("hook")
            top_changes = data.get("top_changes")
            killer_comment = data.get("killer_comment")

            if not isinstance(hook, str):
                raise ValueError("Synthesis field 'hook' must be a string")
            if not isinstance(killer_comment, str):
                raise ValueError("Synthesis field 'killer_comment' must be a string")
            if (
                not isinstance(top_changes, list)
                or len(top_changes) != 3
                or not all(isinstance(item, str) and item.strip() for item in top_changes)
            ):
                raise ValueError(
                    "Synthesis field 'top_changes' must be a list of exactly 3 non-empty strings"
                )

            return {
                "hook": hook,
                "top_changes": list(top_changes),
                "killer_comment": killer_comment,
            }

        except (json.JSONDecodeError, ValueError) as exc:
            if attempt == 0:
                messages = [
                    *messages,
                    {
                        "role": "user",
                        "content": (
                            "Your previous reply was not valid JSON matching the requested "
                            "schema. Reply with ONLY the JSON object."
                        ),
                    },
                ]
                continue

            raise ValueError(f"Synthesis response is invalid after repair attempt: {exc}") from exc

    raise ValueError("Synthesis failed after repair attempt")
