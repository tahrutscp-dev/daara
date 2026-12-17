# Starfish backtests — proof before promises

DEMO — mock provider, not a real prediction

## Method

Outcome was hidden from the simulation; inputs as they stood at launch. Each simulation takes minutes.

## Honest limits

Small sample. Actual totals measured over a longer window than 7 days. Direction is a rough signal, not precision. Mock numbers prove plumbing, not accuracy. Predictions are simulations, not validated probabilities.

## Results

| Case | Launched | Predicted day 7 | Actual total (as of) | Direction predicted/actual | Day-7 error |
|------|----------|-----------------|----------------------|---------------------------|-------------|
| autogpt | 2023-03-30 | 10000 | 170000 (2026-12-15) | viral/viral | — |
| langchain | 2022-10-17 | 10000 | 115000 (2026-12-15) | viral/viral | — |
| ollama | 2023-07-06 | 10000 | 155000 (2026-12-15) | viral/viral | — |
| shadcn-ui | 2023-01-20 | 10000 | 85000 (2026-12-15) | viral/viral | — |
| whisper | 2022-09-21 | 10000 | 78000 (2026-12-15) | viral/viral | — |

## Case hooks

### autogpt
[DEMO] A calm, durable improvement path emerges. — The demo loops of an agent reasoning out loud, searching the web, and writing its own prompts went viral on Twitter and drove a wave of agent experiments.
Source: Approximate public GitHub star count as of 2026-12-15; recorded from public repo page knowledge, not scraped. Day 1/3/7 curve not recorded, so no curve error is scored for this case.

### langchain
[DEMO] A calm, durable improvement path emerges. — The abstraction layer arrived just as engineers needed a common way to stitch together prompts, retrieval, memory, and tools, becoming the default framework for early LLM applications.
Source: Approximate public GitHub star count as of 2026-12-15; recorded from public repo page knowledge, not scraped. Day 1/3/7 curve not recorded, so no curve error is scored for this case. Launch date approximate to first public code release.

### ollama
[DEMO] A calm, durable improvement path emerges. — The polished one-command local model experience and broad model library made it a default tool for developers who wanted local inference without setup friction.
Source: Approximate public GitHub star count as of 2026-12-15; recorded from public repo page knowledge, not scraped. Day 1/3/7 curve not recorded, so no curve error is scored for this case.

### shadcn-ui
[DEMO] A calm, durable improvement path emerges. — The copy-paste ownership model and beautiful, accessible defaults made it the go-to component starting point for React and Tailwind projects.
Source: Approximate public GitHub star count as of 2026-12-15; recorded from public repo page knowledge, not scraped. Day 1/3/7 curve not recorded, so no curve error is scored for this case. Launch date approximate to first public code release.

### whisper
[DEMO] A calm, durable improvement path emerges. — The model's accuracy and ease of use made it the default open speech-to-text tool, with many projects building on it.
Source: Approximate public GitHub star count as of 2026-12-15; recorded from public repo page knowledge, not scraped. Day 1/3/7 curve not recorded, so no curve error is scored for this case.


Summary: DEMO — 5 cases, 5 direction matches in mock mode (plumbing check, not accuracy), mean day-7 absolute % error: n/a.
