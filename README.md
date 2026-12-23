# Starfish by TAHRU

**An AI simulator that predicts whether your launch goes viral.** Starfish rehearses your launch in front of a synthetic crowd of 100 to 1,000 agents and shows you the first seven days, in minutes, before you ship it.

## What it does

Paste a repo, a README, or an idea. Starfish spins up a synthetic crowd of agents and simulates the next seven days in minutes. You get a viral curve for day 1, day 3, and day 7, the strongest hook, three concrete fixes before launch, the sharpest comment from the crowd, and a full transcript of who said what and why.

## Demo

The public demo needs no account, no API key, and no tokens. Point it at a public repo or paste a short idea and watch the simulation run.

## Quickstart

Docker Compose:

    docker compose up --build

Then open http://localhost:8000.

Python mock run:

    python -m starfish run --mock --idea "Your idea here"

Web app:

    uvicorn starfish.web:app --reload

## Bring your own key

Starfish can talk to DeepSeek, OpenAI, Anthropic, or any OpenAI-compatible endpoint. Set STARFISH_API_KEY in your environment. The mock mode still works without a key if you just want to feel the shape of the tool.

## Run sizes

You can run crowds of 100, 250, 500, or 1000 agents. There is no hard agent cap. Bigger runs take longer but give a richer transcript and a steadier curve.

## Backtests and prediction pages

The web app includes a backtest view for past runs and a prediction view for current runs. Each run stores its curve, hooks, fixes, comments, and transcript so you can compare what changed after edits.

## Agent cards

Every agent has a fifteen-dimension card covering traits, habits, platform preferences, emotional posture, and how likely they are to amplify something. Starfish mixes sector-specific crowds with general audiences so the curve is not just one echo chamber.

## Open core

This repository is the open-core engine plus the GitHub pack, released under Apache 2.0. Hosted Pro and additional packs are available at tahru.com/starfish. The local vault convergence score ships with a basic implementation by default. Optional API-call packs can be plugged in; see docs/VAULT_API.md.

## Simulation note

Starfish predictions are simulations, not validated probabilities. The seven-day curve is a creative stress test, not a guarantee of real-world outcomes. Use it to sharpen the work before you publish.

## Byline

W. T. McKnight, FRTSA, TAHRU

## Contact

starfish@tahru.com
