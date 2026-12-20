from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from .config import StarfishConfig, VALID_AGENT_COUNTS
from .engine import run_simulation
from .packs import get_pack
from .providers import MockChatClient


DEFAULT_CASES_DIR = Path("backtests/cases")
PACKAGE_DEMO_CASES_DIR = Path(__file__).resolve().parent / "demo_cases"
DEFAULT_RESULTS_PATH = Path("backtests/results.json")
DEFAULT_REPORT_PATH = Path("backtests/REPORT.md")


class BacktestError(ValueError):
    """Raised when a case file is missing, invalid, or malformed."""


def _parse_iso_date(value: str, field: str, source: str) -> None:
    """Validate an ISO date string in YYYY-MM-DD format."""
    try:
        datetime.fromisoformat(value)
    except ValueError:
        raise BacktestError(f"{source}: invalid {field} date '{value}'") from None


def validate_case(case: Any, source: str = "<case>") -> dict:
    """Validate a single case dictionary and return it unchanged.

    Required keys: slug, pack, repo, launch_date, inputs, outcome.
    """
    if not isinstance(case, dict):
        raise BacktestError(f"{source}: case must be a JSON object")
    for key in ("slug", "pack", "repo", "launch_date", "inputs", "outcome"):
        if key not in case:
            raise BacktestError(f"{source}: missing required key '{key}'")
    slug = case["slug"]
    if not isinstance(slug, str) or not slug.strip():
        raise BacktestError(f"{source}: slug must be a non-empty string")
    pack = case["pack"]
    if not isinstance(pack, str):
        raise BacktestError(f"{source}: pack must be a string")
    try:
        get_pack(pack)
    except ValueError:
        raise BacktestError(f"{source}: unknown pack '{pack}'") from None
    repo = case["repo"]
    if not isinstance(repo, str) or not repo.strip():
        raise BacktestError(f"{source}: repo must be a non-empty string")
    launch_date = case["launch_date"]
    if not isinstance(launch_date, str):
        raise BacktestError(f"{source}: launch_date must be a string")
    _parse_iso_date(launch_date, "launch_date", source)

    inputs = case["inputs"]
    if not isinstance(inputs, dict) or len(inputs) == 0:
        raise BacktestError(f"{source}: inputs must be a non-empty object")
    for k, v in inputs.items():
        if not isinstance(k, str) or not isinstance(v, str):
            raise BacktestError(f"{source}: inputs must map strings to strings")
    leaked = {"stars_total", "as_of", "source_note", "curve", "hook_note", "outcome"} & set(inputs)
    if leaked:
        raise BacktestError(
            f"{source}: inputs must not contain outcome fields {sorted(leaked)}; "
            "the outcome stays hidden from the simulation"
        )

    outcome = case["outcome"]
    if not isinstance(outcome, dict):
        raise BacktestError(f"{source}: outcome must be an object")
    if "stars_total" not in outcome:
        raise BacktestError(f"{source}: outcome.stars_total is required")
    stars_total = outcome["stars_total"]
    if not isinstance(stars_total, int) or isinstance(stars_total, bool) or stars_total < 0:
        raise BacktestError(f"{source}: outcome.stars_total must be an integer >= 0")
    if "as_of" not in outcome:
        raise BacktestError(f"{source}: outcome.as_of is required")
    as_of = outcome["as_of"]
    if not isinstance(as_of, str):
        raise BacktestError(f"{source}: outcome.as_of must be a string")
    _parse_iso_date(as_of, "outcome.as_of", source)
    if "source_note" not in outcome:
        raise BacktestError(f"{source}: outcome.source_note is required")
    source_note = outcome["source_note"]
    if not isinstance(source_note, str):
        raise BacktestError(f"{source}: outcome.source_note must be a string")

    if "curve" in outcome:
        curve = outcome["curve"]
        if not isinstance(curve, list):
            raise BacktestError(f"{source}: outcome.curve must be a list")
        seen_days: set[int] = set()
        for entry in curve:
            if not isinstance(entry, dict):
                raise BacktestError(f"{source}: each outcome.curve entry must be an object")
            if "day" not in entry or "value" not in entry:
                raise BacktestError(f"{source}: outcome.curve entry requires day and value")
            day = entry["day"]
            value = entry["value"]
            if day not in (1, 3, 7) or not isinstance(day, int) or isinstance(day, bool):
                raise BacktestError(f"{source}: outcome.curve day must be 1, 3, or 7")
            if not isinstance(value, int) or isinstance(value, bool) or value < 0:
                raise BacktestError(f"{source}: outcome.curve value must be an integer >= 0")
            if day in seen_days:
                raise BacktestError(f"{source}: duplicate day {day} in outcome.curve")
            seen_days.add(day)

    if "hook_note" in outcome:
        hook_note = outcome["hook_note"]
        if not isinstance(hook_note, str):
            raise BacktestError(f"{source}: outcome.hook_note must be a string")

    return case


def load_cases(cases_dir: Path = DEFAULT_CASES_DIR) -> list[dict]:
    """Load and validate all case files from the given directory.

    Files are read as JSON and sorted by case slug.
    Raises BacktestError if the directory is missing or empty, or any file is invalid.
    """
    path = Path(cases_dir)
    if not path.exists() or not path.is_dir():
        raise BacktestError(f"cases directory not found: {path}")

    case_files = sorted(path.glob("*.json"))
    if not case_files:
        raise BacktestError(f"no case files found in {path}")

    cases: list[dict] = []
    for file_path in case_files:
        try:
            raw = file_path.read_text(encoding="utf-8")
            data = json.loads(raw)
        except (OSError, json.JSONDecodeError) as exc:
            raise BacktestError(f"{file_path.name}: {exc}") from exc
        validated = validate_case(data, source=file_path.name)
        cases.append(validated)

    cases.sort(key=lambda c: c["slug"])
    return cases


def direction_for(value: int) -> str:
    """Return a rough direction label for a star count."""
    if value >= 1000:
        return "viral"
    if value >= 100:
        return "steady"
    return "flat"


def _get_day_value(curve: list[dict], day: int) -> Optional[int]:
    """Return the value for a specific day from a curve list, or None."""
    for entry in curve:
        if entry.get("day") == day:
            return entry.get("value")
    return None


def _pct_error(predicted: int, actual: int) -> Optional[float]:
    """Calculate absolute percent error, or None when actual is zero."""
    if actual == 0:
        return None
    return abs(predicted - actual) / actual * 100


def score_case(case: dict, result: Any) -> dict:
    """Score a single simulation result against the hidden outcome.

    Honesty note: actual_direction uses total stars as of the outcome date,
    a longer window than 7 days; direction_match is a rough signal, not precision.
    """
    predicted_curve = [{"day": int(day), "value": int(value)} for day, value in result.curve]
    outcome = case["outcome"]
    actual_curve = outcome.get("curve", [])
    if not isinstance(actual_curve, list):
        actual_curve = []

    # Build day lookups for error comparison
    predicted_by_day = {entry["day"]: entry["value"] for entry in predicted_curve}
    actual_by_day = {entry["day"]: entry["value"] for entry in actual_curve}
    common_days = sorted(set(predicted_by_day.keys()) & set(actual_by_day.keys()))

    curve_errors = []
    for day in common_days:
        pred = predicted_by_day[day]
        act = actual_by_day[day]
        abs_error = abs(pred - act)
        pct = _pct_error(pred, act)
        curve_errors.append(
            {
                "day": day,
                "predicted": pred,
                "actual": act,
                "abs_error": abs_error,
                "pct_error": pct,
            }
        )

    day7_error = _get_day_value(
        [{"day": e["day"], "value": e["pct_error"]} for e in curve_errors], 7
    )
    error_pct = day7_error

    if predicted_curve:
        day7_pred = _get_day_value(predicted_curve, 7)
        if day7_pred is None:
            day7_pred = predicted_curve[-1]["value"]
    else:
        day7_pred = 0
    predicted_direction = direction_for(day7_pred)

    actual_direction = direction_for(outcome["stars_total"])
    direction_match = predicted_direction == actual_direction

    return {
        "slug": case["slug"],
        "repo": case["repo"],
        "pack": case["pack"],
        "launch_date": case["launch_date"],
        "predicted_curve": predicted_curve,
        "actual_curve": actual_curve,
        "stars_total": outcome["stars_total"],
        "outcome_as_of": outcome["as_of"],
        "source_note": outcome.get("source_note", ""),
        "curve_errors": curve_errors,
        "error_pct": error_pct,
        "predicted_direction": predicted_direction,
        "actual_direction": actual_direction,
        "direction_match": direction_match,
        "hook": result.hook,
        "hook_note": outcome.get("hook_note", ""),
        "top_changes": result.top_changes,
        "killer_comment": result.killer_comment,
    }


def _compute_summary(cases: list[dict]) -> dict:
    """Recompute summary statistics from a list of scored cases."""
    count = len(cases)
    direction_matches = sum(1 for c in cases if c.get("direction_match"))
    error_values = [abs(c["error_pct"]) for c in cases if c.get("error_pct") is not None]
    mean_abs_pct_error_day7 = sum(error_values) / len(error_values) if error_values else None
    return {
        "count": count,
        "direction_matches": direction_matches,
        "mean_abs_pct_error_day7": mean_abs_pct_error_day7,
    }


def run_backtests(
    cases: list[dict],
    config: StarfishConfig,
    client: Any = None,
    agent_count: int = 100,
    seed: int = 42,
) -> dict:
    """Run simulations for all cases, hiding outcome data.

    Only case["inputs"] is passed to run_simulation; outcome is never seen by the simulation.
    """
    if agent_count not in VALID_AGENT_COUNTS:
        raise BacktestError(f"invalid agent_count {agent_count}; must be one of {VALID_AGENT_COUNTS}")

    demo = isinstance(client, MockChatClient) or bool(getattr(client, "is_mock", False))

    scored_cases: list[dict] = []
    first_metadata: Optional[dict] = None

    for case in cases:
        # Outcome is hidden from the simulation: pass only inputs.
        result = run_simulation(
            pack_slug=case["pack"],
            inputs=case["inputs"],
            agent_count=agent_count,
            config=config,
            client=client,
            seed=seed,
        )
        scored = score_case(case, result)
        scored_cases.append(scored)
        if first_metadata is None:
            first_metadata = getattr(result, "metadata", None) or {}

    generated_at = datetime.now(timezone.utc).isoformat()

    # Provider/model from first result metadata, fallback to config attributes.
    provider = "unknown"
    model = "unknown"
    if first_metadata:
        provider = first_metadata.get("provider", getattr(config, "provider", "unknown"))
        model = first_metadata.get("model", getattr(config, "model", "unknown"))
    else:
        provider = getattr(config, "provider", "unknown")
        model = getattr(config, "model", "unknown")

    if demo:
        stamp = "DEMO — mock provider, not a real prediction"
    else:
        stamp = f"Provider: {provider} ({model}), run {generated_at}"

    summary = _compute_summary(scored_cases)

    return {
        "generated_at": generated_at,
        "provider": provider,
        "model": model,
        "demo": demo,
        "stamp": stamp,
        "agent_count": agent_count,
        "seed": seed,
        "cases": scored_cases,
        "summary": summary,
    }


def render_report(results: dict) -> str:
    """Render a human-readable Markdown report from backtest results."""
    lines: list[str] = []
    lines.append("# Starfish backtests — proof before promises")
    lines.append("")
    lines.append(results.get("stamp", ""))
    lines.append("")
    lines.append("## Method")
    lines.append("")
    lines.append("Outcome was hidden from the simulation; inputs as they stood at launch. "
                 "Each simulation takes minutes.")
    lines.append("")
    lines.append("## Honest limits")
    lines.append("")
    lines.append("Small sample. Actual totals measured over a longer window than 7 days. "
                 "Direction is a rough signal, not precision. "
                 "Mock numbers prove plumbing, not accuracy. "
                 "Predictions are simulations, not validated probabilities.")
    lines.append("")
    lines.append("## Results")
    lines.append("")
    lines.append("| Case | Launched | Predicted day 7 | Actual total (as of) | Direction predicted/actual | Day-7 error |")
    lines.append("|------|----------|-----------------|----------------------|---------------------------|-------------|")

    for case in results.get("cases", []):
        slug = case.get("slug") or case.get("repo", "?")
        launched = case.get("launch_date", "?")
        day7_pred = _get_day_value(case.get("predicted_curve", []), 7)
        if day7_pred is None and case.get("predicted_curve"):
            day7_pred = case["predicted_curve"][-1].get("value", "")
        actual_total = case.get("stars_total", "?")
        as_of = case.get("outcome_as_of", "?")
        direction = f"{case.get('predicted_direction','?')}/{case.get('actual_direction','?')}"
        error_pct = case.get("error_pct")
        error_str = f"{error_pct:.1f}%" if error_pct is not None else "—"
        lines.append(
            f"| {slug} | {launched} | {day7_pred} | {actual_total} ({as_of}) | {direction} | {error_str} |"
        )

    lines.append("")
    lines.append("## Case hooks")
    lines.append("")
    for case in results.get("cases", []):
        slug = case.get("slug") or case.get("repo", "?")
        hook = case.get("hook", "")
        hook_note = case.get("hook_note", "")
        lines.append(f"### {slug}")
        lines.append(f"{hook} — {hook_note}" if hook_note else hook)
        if case.get("source_note"):
            lines.append(f"Source: {case['source_note']}")
        lines.append("")

    summary = results.get("summary", {})
    count = summary.get("count", 0)
    matches = summary.get("direction_matches", 0)
    mean_err = summary.get("mean_abs_pct_error_day7")
    mean_str = f"{mean_err:.1f}%" if mean_err is not None else "n/a"
    lines.append("")
    if results.get("demo"):
        lines.append(f"Summary: DEMO — {count} cases, {matches} direction matches "
                     f"in mock mode (plumbing check, not accuracy), "
                     f"mean day-7 absolute % error: {mean_str}.")
    else:
        lines.append(f"Summary: {count} cases, {matches} direction matches, "
                     f"mean day-7 absolute % error: {mean_str}.")

    return "\n".join(lines) + "\n"


def write_results(
    results: dict,
    results_path: Path = DEFAULT_RESULTS_PATH,
    report_path: Path = DEFAULT_REPORT_PATH,
) -> tuple[Path, Path]:
    """Write results JSON and Markdown report, creating parent directories."""
    results_path = Path(results_path)
    report_path = Path(report_path)
    results_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)

    with results_path.open("w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
        f.write("\n")

    report = render_report(results)
    with report_path.open("w", encoding="utf-8") as f:
        f.write(report)

    return results_path, report_path


def load_local_results(results_path: Path = DEFAULT_RESULTS_PATH) -> Optional[dict]:
    """Load locally saved results JSON if present and well-formed.

    Returns None if missing, unreadable, or not a dict with a 'cases' list.
    """
    path = Path(results_path)
    if not path.exists():
        return None
    try:
        raw = path.read_text(encoding="utf-8")
        data = json.loads(raw)
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(data, dict) or not isinstance(data.get("cases"), list):
        return None
    return data


def persist_results(results: dict, client: Any) -> int:
    """Persist each case as a row in Supabase via client.insert_backtest.

    Returns the number of rows written. If client is None or lacks insert_backtest,
    returns 0. Exceptions from the client are allowed to propagate; the caller
    is responsible for handling them.
    """
    if client is None or not hasattr(client, "insert_backtest"):
        return 0

    rows_written = 0
    generated_at = results.get("generated_at", "")
    demo = results.get("demo", False)
    provider = results.get("provider", "")
    model = results.get("model", "")

    for case in results.get("cases", []):
        row = {
            "repo": case.get("repo", ""),
            "predicted": {
                "slug": case.get("slug", ""),
                "pack": case.get("pack", ""),
                "launch_date": case.get("launch_date", ""),
                "curve": case.get("predicted_curve", []),
                "direction": case.get("predicted_direction", ""),
                "hook": case.get("hook", ""),
                "demo": demo,
                "provider": provider,
                "model": model,
                "generated_at": generated_at,
            },
            "actual": {
                "source_note": case.get("source_note", ""),
                "hook_note": case.get("hook_note", ""),
                "stars_total": case.get("stars_total"),
                "as_of": case.get("outcome_as_of", ""),
                "curve": case.get("actual_curve", []),
                "direction": case.get("actual_direction", ""),
            },
            "error_pct": case.get("error_pct"),
            "published_at": generated_at,
        }
        client.insert_backtest(row)
        rows_written += 1

    return rows_written


def _safe_dict(value: Any) -> dict:
    """Return a dict if value is already a dict, else an empty dict."""
    return value if isinstance(value, dict) else {}


def _convert_supabase_rows(rows: list[dict]) -> Optional[dict]:
    """Convert raw Supabase backtest rows into the results shape.

    Tolerant of missing keys; returns None if rows contain no usable data.
    """
    if not rows:
        return None

    generated_at = ""
    demo = False
    cases: list[dict] = []
    first_provider = "unknown"
    first_model = "unknown"
    have_meta = False

    for row in rows:
        predicted = _safe_dict(row.get("predicted"))
        actual = _safe_dict(row.get("actual"))
        published_at = row.get("published_at") or ""
        if published_at and (not generated_at or published_at > generated_at):
            generated_at = published_at
        if predicted.get("demo"):
            demo = True
        if not have_meta and predicted:
            first_provider = predicted.get("provider", "unknown")
            first_model = predicted.get("model", "unknown")
            have_meta = True

        repo = row.get("repo", "")
        predicted_curve = predicted.get("curve", [])
        actual_curve = actual.get("curve", [])
        predicted_direction = predicted.get("direction", "")
        actual_direction = actual.get("direction", "")
        error_pct = row.get("error_pct")
        # Recompute direction_match from stored directions if present.
        direction_match = predicted_direction == actual_direction if predicted_direction and actual_direction else None

        cases.append(
            {
                "slug": predicted.get("slug") or repo,
                "repo": repo,
                "pack": predicted.get("pack", ""),
                "launch_date": predicted.get("launch_date", ""),
                "predicted_curve": predicted_curve,
                "actual_curve": actual_curve,
                "stars_total": actual.get("stars_total"),
                "outcome_as_of": actual.get("as_of", ""),
                "source_note": actual.get("source_note", ""),
                "curve_errors": [],  # not stored; empty for public view
                "error_pct": error_pct,
                "predicted_direction": predicted_direction,
                "actual_direction": actual_direction,
                "direction_match": direction_match,
                "hook": predicted.get("hook", ""),
                "hook_note": actual.get("hook_note", ""),
                "top_changes": [],
                "killer_comment": "",
            }
        )

    if not cases:
        return None

    provider = first_provider
    model = first_model
    if demo:
        stamp = "DEMO — mock provider, not a real prediction"
    else:
        stamp = f"Provider: {provider} ({model}), run {generated_at}"

    summary = _compute_summary(cases)

    return {
        "generated_at": generated_at,
        "provider": provider,
        "model": model,
        "demo": demo,
        "stamp": stamp,
        "agent_count": None,
        "seed": None,
        "cases": cases,
        "summary": summary,
        "source": "supabase",
    }


def load_results_for_page(
    client: Any = None,
    results_path: Path = DEFAULT_RESULTS_PATH,
) -> Optional[dict]:
    """Load results for public display, preferring Supabase if available.

    If client has list_backtests, attempt to fetch up to 50 rows. On exception
    or empty result, fall back to local JSON. Returns None if both fail.
    """
    if client is not None and hasattr(client, "list_backtests"):
        try:
            rows = client.list_backtests(limit=50)
            if rows:
                converted = _convert_supabase_rows(rows)
                if converted is not None:
                    return converted
        except Exception:
            pass

    local = load_local_results(results_path)
    if local is not None:
        local = dict(local)
        local.setdefault("source", "local")
        return local
    return None

DEMO_CASE_ORDER = (
    "starfish-self", "ollama", "autogpt", "langchain", "shadcn-ui", "whisper",
    "developer-roadmap", "build-your-own-x", "free-programming-books",
    "awesome", "the-art-of-command-line", "coding-interview-university",
)

DEMO_CASE_DISPLAY = {
    "starfish-self": (
        "Starfish",
        "Starfish predicts its own launch — the rehearsal we score in public on day 1, day 3 and day 7.",
    ),
    "ollama": ("Ollama", "Run large language models on your own machine with a single command."),
    "autogpt": ("AutoGPT", "The autonomous AI agent that kicked off the agent wave."),
    "langchain": ("LangChain", "The framework developers reached for when building LLM apps."),
    "shadcn-ui": ("shadcn-ui", "Copy-paste React components that you own and can restyle."),
    "whisper": ("Whisper", "OpenAI's open-source speech recognition model."),
    "developer-roadmap": (
        "Developer Roadmap",
        "Visual, community-maintained charts of what to learn next, for every developer path.",
    ),
    "build-your-own-x": (
        "Build Your Own X",
        "Learn programming by recreating Git, Docker, a database and more, from scratch.",
    ),
    "free-programming-books": (
        "Free Programming Books",
        "Free books, courses and tutorials for every language and topic, in dozens of languages.",
    ),
    "awesome": ("Awesome", "The curated list of curated lists — the best resources for hundreds of topics."),
    "the-art-of-command-line": (
        "The Art of Command Line",
        "Master the command line in one page — the whole skill in a single document.",
    ),
    "coding-interview-university": (
        "Coding Interview University",
        "A complete, public computer-science study plan for self-taught developers.",
    ),
}


def load_demo_cases(cases_dir: Optional[Path] = None) -> list[dict]:
    cards: list[dict] = []
    for slug in DEMO_CASE_ORDER:
        if cases_dir is not None:
            case_path = cases_dir / f"{slug}.json"
        else:
            case_path = PACKAGE_DEMO_CASES_DIR / f"{slug}.json"
            if not case_path.exists():
                case_path = DEFAULT_CASES_DIR / f"{slug}.json"
        if not case_path.exists():
            continue
        with case_path.open("r", encoding="utf-8") as fh:
            raw = json.load(fh)
        case = validate_case(raw, source=str(case_path))
        name, blurb = DEMO_CASE_DISPLAY.get(slug, (case.get("repo", ""), ""))
        cards.append(
            {
                "slug": slug,
                "name": name,
                "blurb": blurb,
                "launch_year": int(case["launch_date"][:4]),
                "launch_date": case["launch_date"],
                "repo": case["repo"],
                "pack": case["pack"],
                "inputs": case["inputs"],
                "case": case,
            }
        )
    return cards


def demo_seed_for_slug(slug: str) -> int:
    """Return the stable per-case demo seed (Job 028).

    Every demo case runs on its own seed, derived from the case slug, so
    two cases never produce the same roster, transcript or curve shape —
    and the same case always replays identically.
    """
    digest = hashlib.sha256(f"starfish-demo:{slug}".encode("utf-8")).hexdigest()
    return int(digest[:8], 16) % 100_000


def demo_case_by_slug(slug: str, cases_dir: Optional[Path] = None) -> Optional[dict]:
    for card in load_demo_cases(cases_dir):
        if card["slug"] == slug:
            return card
    return None


def build_demo_comparison(case: dict, result: Any) -> dict:
    scored = score_case(case, result)
    pending = "pending" in str(case["outcome"].get("source_note") or "").lower()
    return {
        "label": "Backtest",
        "slug": scored["slug"],
        "name": DEMO_CASE_DISPLAY.get(scored["slug"], (scored["repo"], ""))[0],
        "repo": scored["repo"],
        "launch_date": scored["launch_date"],
        "predicted_curve": scored["predicted_curve"],
        "predicted_direction": scored["predicted_direction"],
        "actual_direction": scored["actual_direction"],
        "direction_match": scored["direction_match"] if not pending else False,
        "stars_total": scored["stars_total"],
        "outcome_as_of": scored["outcome_as_of"],
        "source_note": scored["source_note"],
        "hook_note": scored["hook_note"],
        "curve_errors": scored["curve_errors"],
        "error_pct": scored["error_pct"],
        "pending": pending,
    }
