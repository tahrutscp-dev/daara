# Backtests Method

## Purpose
We run backtests to see whether the same simulation direction we would have used at launch matches public outcomes on known cases. This is proof of direction only. Backtests are simulations; they do not produce validated probabilities.

## Method
1. Select a case from `backtests/cases/*.json`. The case includes public launch inputs and a hidden outcome.
2. Run the simulation with only the launch-time `inputs`.
3. Score the run against the hidden `outcome`.
4. Write local results to `backtests/results.json` and `backtests/REPORT.md`.
5. If `--persist` is set and server-side secrets are present, write the result to Supabase.

CLI:
`python -m starfish backtest [--mock] [--case <slug>] [--agents 100] [--persist]`

## Case file format
- `slug`: short case name
- `pack`: grouping label
- `repo`: repository or project name
- `launch_date`: public launch date
- `inputs`: the exact inputs available at launch
- `outcome`: the held-out public result

Example seed case with no recorded day curve:
    {
      "slug": "ollama",
      "pack": "github",
      "repo": "ollama/ollama",
      "launch_date": "2023-07-06",
      "inputs": {
        "repo_url": "https://github.com/ollama/ollama",
        "readme": "Run large language models locally with a single command...",
        "idea": "One command to run open models on your own machine."
      },
      "outcome": {
        "stars_total": 155000,
        "as_of": "2026-12-15",
        "source_note": "Approximate public star total from GitHub as of the as_of date."
      }
    }

Optional `curve` inside `outcome`, when a public 1/3/7-day record exists:
    "curve": [
      {"day": 1, "value": 1200},
      {"day": 3, "value": 4700},
      {"day": 7, "value": 9800}
    ],
    "hook_note": "What actually carried it, in one sentence."

## Scoring
Predicted direction uses the simulated day-7 value against these thresholds; actual direction uses the recorded star total:
- Viral: at least 1,000 stars
- Steady: at least 100 stars
- Flat: below 100 stars

When `curve` is present, the report also calculates day-7 percent error as:
`abs(simulated_day7 - actual_day7) / actual_day7 * 100`

Actual totals are measured over a longer public window than the 7-day curve, so the day-7 error is only a short-horizon check. Seed cases currently have no recorded day curve.

## Cold-start note (Job 050)
Live runs can start from the launcher's current reach — the audience they already have, fitted to the launch's realm and languages (Job 050). The backtest cases carry no launch-time reach data: nobody recorded what these projects' creators could reach on launch day. Every backtest therefore runs in cold-start mode (base 0), exactly as runs behaved before Job 050, and the published backtest numbers are unchanged by it.

## Honest limits
- Seed sample is small.
- Seed star totals are approximate public totals, not exact counts.
- Actual totals cover a longer window than 7 days.
- Seed cases have no day curve, so day-7 error is not available for them.
- Mock mode stamps results `DEMO` and proves plumbing, not accuracy.
- These are simulations, not validated probabilities.

## Storage
Local results live in:
- `backtests/results.json`
- `backtests/REPORT.md`

Supabase table: `backtests`.
- Public read.
- Writes need a server-side secret key.
- `--persist` enables writes.
- When Supabase config is absent, the app reads local results.
- Egress should request only the columns needed for the results page.

## Adding cases checklist
1. Use public facts only.
2. Include a `source_note` for the outcome.
3. Put every launch-time input in `inputs`.
4. Do not include the outcome or any later information in `inputs`.
5. Add an optional `curve` only when a public 1/3/7-day record exists.

W. T. McKnight, FRTSA, TAHRU
