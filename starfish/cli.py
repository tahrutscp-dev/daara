"""Command-line interface for Starfish by TAHRU.

The CLI deliberately emits a metadata subset (provider, model, reachable_audience,
days, curve_unit, curve_label) and drops day_summaries for readable output. The full
simulation metadata object contains additional fields such as day_summaries; the CLI
output does not reproduce it verbatim.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .backtests import (
    DEFAULT_CASES_DIR,
    DEFAULT_REPORT_PATH,
    DEFAULT_RESULTS_PATH,
    BacktestError,
    load_cases,
    persist_results,
    run_backtests,
    write_results,
)
from .config import StarfishConfig, load_config
from .engine import run_simulation
from .packs import get_pack
from .providers import MockChatClient, ProviderError
from .simulation import BudgetExceededError
from .transcript import save_transcript_json

_PACK_INPUT_FIELDS = (
    "repo_url",
    "readme",
    "idea",
    "platform",
    "post_text",
    "media_description",
    "product_name",
    "tagline",
    "description",
    "title",
    "genre",
    "synopsis",
    "chapter_text",
    "pitch",
    "target_customer",
    "price_change",
)


def _build_inputs(args: argparse.Namespace) -> dict:
    inputs: dict = {}

    flag_fields = {
        "repo_url": args.repo_url,
        "idea": args.idea,
        "platform": args.platform,
        "post_text": args.post_text,
        "media_description": args.media_description,
        "product_name": args.product_name,
        "tagline": args.tagline,
        "description": args.description,
        "title": args.title,
        "genre": args.genre,
        "synopsis": args.synopsis,
        "chapter_text": args.chapter_text,
        "pitch": args.pitch,
        "target_customer": args.target_customer,
        "price_change": args.price_change,
    }

    for field, value in flag_fields.items():
        if value:
            inputs[field] = value

    if args.readme:
        path = Path(args.readme)
        if not path.is_file():
            raise FileNotFoundError(f"readme file not found: {args.readme}")
        readme_content = path.read_text(encoding="utf-8")
        if readme_content:
            inputs["readme"] = readme_content

    for raw_override in args.inputs_override:
        if "=" not in raw_override:
            raise ValueError("--input must be KEY=VALUE")
        key, value = raw_override.split("=", 1)
        key = key.strip().replace("-", "_")
        if not key:
            raise ValueError("--input key cannot be empty")
        if key not in _PACK_INPUT_FIELDS:
            raise ValueError(f"unknown input key: {key}")
        value = value.strip()
        if value:
            inputs[key] = value

    return inputs


def _add_backtest_parser(subparsers) -> None:
    parser = subparsers.add_parser(
        "backtest",
        help="Run backtests against launches that already happened",
    )
    parser.add_argument("--mock", action="store_true", help="Use deterministic mock provider")
    parser.add_argument("--case", dest="case_slug", default=None, help="Only run this case slug")
    parser.add_argument("--agents", type=int, default=100, help="Agent count (default: 100)")
    parser.add_argument("--seed", type=int, default=42, help="Random seed (default: 42)")
    parser.add_argument("--provider", default="deepseek", help="Provider name (default: deepseek)")
    parser.add_argument("--model", default=None, help="Model name override")
    parser.add_argument("--base-url", default=None, help="Provider base URL override")
    parser.add_argument("--cases-dir", default=None, help="Case files directory")
    parser.add_argument("--results", default=None, help="Results JSON path")
    parser.add_argument("--report", default=None, help="Report markdown path")
    parser.add_argument(
        "--persist",
        action="store_true",
        help="Also persist to hosted backtests storage when configured",
    )


def _run_backtest_command(args: argparse.Namespace) -> int:
    try:
        cases_dir = Path(args.cases_dir) if args.cases_dir else DEFAULT_CASES_DIR
        results_path = Path(args.results) if args.results else DEFAULT_RESULTS_PATH
        report_path = Path(args.report) if args.report else DEFAULT_REPORT_PATH

        cases = load_cases(cases_dir)
        if args.case_slug:
            matching = [case for case in cases if case["slug"] == args.case_slug]
            if not matching:
                available = ", ".join(sorted(case["slug"] for case in cases))
                print(f"error: unknown case slug: {args.case_slug}", file=sys.stderr)
                print(f"available case slugs: {available}", file=sys.stderr)
                return 2
            cases = matching

        if args.mock:
            config = StarfishConfig(
                provider="deepseek",
                api_key="mock",
                agent_count=args.agents,
                base_url="https://api.deepseek.com",
                model="mock",
            )
            client = MockChatClient()
        else:
            config = load_config(
                provider=args.provider,
                agent_count=args.agents,
                base_url=args.base_url,
                model=args.model,
            )
            client = None

        results = run_backtests(
            cases,
            config,
            client=client,
            agent_count=args.agents,
            seed=args.seed,
        )
        written_results, written_report = write_results(
            results,
            results_path=results_path,
            report_path=report_path,
        )

        print(results["stamp"])
        for case in results["cases"]:
            day7 = next(
                (point["value"] for point in case["predicted_curve"] if point["day"] == 7),
                None,
            )
            verdict = "match" if case["direction_match"] else "miss"
            print(
                f"{case['repo']}: predicted day 7 {day7} vs actual total "
                f"{case['stars_total']} (as of {case['outcome_as_of']}), "
                f"direction {case['predicted_direction']}/{case['actual_direction']} {verdict}"
            )
        summary = results["summary"]
        demo_note = " (DEMO mock plumbing check, not accuracy)" if results.get("demo") else ""
        print(
            f"Direction matched {summary['direction_matches']} of {summary['count']} cases.{demo_note}"
        )
        print(f"Results: {written_results}")
        print(f"Report: {written_report}")

        if args.persist:
            # Hosted persistence lives on the private side of the wall;
            # the public tree ships without the hosted_persistence module.
            try:
                from .hosted_persistence import persist_backtests
            except ImportError:
                print("Persistence skipped: hosted persistence is not in this build. Local results written.")
            else:
                try:
                    rows = persist_backtests(results)
                except Exception as exc:
                    print(f"error: persistence failed: {exc}", file=sys.stderr)
                    return 2
                if rows is None:
                    print("Persistence skipped: hosted persistence is not configured. Local results written.")
                else:
                    print(f"Persisted {rows} backtest rows to hosted storage.")

        return 0

    except (
        BacktestError,
        ValueError,
        ProviderError,
        BudgetExceededError,
        FileNotFoundError,
    ) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="starfish",
        description="Starfish by TAHRU spread simulator",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    run_parser = subparsers.add_parser("run", help="Run a spread simulation")
    run_parser.add_argument("--pack", default="github", help="Pack slug (default: github)")
    run_parser.add_argument("--repo-url", default=None, help="Repository URL")
    run_parser.add_argument("--readme", default=None, help="Path to README file")
    run_parser.add_argument("--idea", default=None, help="Project idea or description")
    run_parser.add_argument("--platform", default=None, help="Platform input")
    run_parser.add_argument("--post-text", default=None, help="Post text input")
    run_parser.add_argument("--media-description", default=None, help="Media description input")
    run_parser.add_argument("--product-name", default=None, help="Product name input")
    run_parser.add_argument("--tagline", default=None, help="Tagline input")
    run_parser.add_argument("--description", default=None, help="Description input")
    run_parser.add_argument("--title", default=None, help="Title input")
    run_parser.add_argument("--genre", default=None, help="Genre input")
    run_parser.add_argument("--synopsis", default=None, help="Synopsis input")
    run_parser.add_argument("--chapter-text", default=None, help="Chapter text input")
    run_parser.add_argument("--pitch", default=None, help="Pitch input")
    run_parser.add_argument("--target-customer", default=None, help="Target customer input")
    run_parser.add_argument("--price-change", default=None, help="Price change input")
    run_parser.add_argument(
        "--input",
        action="append",
        default=[],
        dest="inputs_override",
        metavar="KEY=VALUE",
        help="Generic input override; may be repeated",
    )
    run_parser.add_argument("--agents", type=int, default=100, help="Agent count (default: 100)")
    run_parser.add_argument("--seed", type=int, default=42, help="Random seed (default: 42)")
    run_parser.add_argument("--provider", default="deepseek", help="Provider name (default: deepseek)")
    run_parser.add_argument("--model", default=None, help="Model name override")
    run_parser.add_argument("--base-url", default=None, help="Provider base URL override")
    run_parser.add_argument("--mock", action="store_true", help="Use deterministic mock provider")

    _add_backtest_parser(subparsers)

    args = parser.parse_args(argv)

    if args.command == "backtest":
        return _run_backtest_command(args)

    try:
        get_pack(args.pack)
        inputs = _build_inputs(args)

        if args.mock:
            config = StarfishConfig(
                provider="deepseek",
                api_key="mock",
                agent_count=args.agents,
                base_url="https://api.deepseek.com",
                model="mock",
            )
            client = MockChatClient()
        else:
            config = load_config(
                provider=args.provider,
                agent_count=args.agents,
                base_url=args.base_url,
                model=args.model,
            )
            client = None

        result = run_simulation(
            pack_slug=args.pack,
            inputs=inputs,
            agent_count=args.agents,
            config=config,
            client=client,
            seed=args.seed,
        )

        output: dict = {
            "pack": result.pack_slug,
            "agent_count": result.agent_count,
            "status": result.status,
            "curve": [{"day": day, "value": stars, "stars": stars} for day, stars in result.curve],
            "hook": result.hook,
            "top_changes": list(result.top_changes),
            "killer_comment": result.killer_comment,
            "usage": result.usage,
            "seed": result.seed,
            "metadata": {
                "provider": result.metadata.get("provider"),
                "model": result.metadata.get("model"),
                "reachable_audience": result.metadata.get("reachable_audience", 10000),
                "days": result.metadata.get("days", 7),
                "curve_unit": result.metadata.get("curve_unit", "stars"),
                "curve_label": result.metadata.get("curve_label", "Stars"),
            },
        }

        transcript_path = save_transcript_json(
            result.transcript,
            f"transcripts/{args.pack}-seed{args.seed}-transcript.json",
        )
        output["transcript_path"] = transcript_path

        if args.mock:
            output["demo"] = True
            output["note"] = "Demo mode: mock provider output, not a real prediction."

        print(json.dumps(output, indent=2))
        return 0

    except (
        ValueError,
        NotImplementedError,
        ProviderError,
        BudgetExceededError,
        FileNotFoundError,
    ) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
