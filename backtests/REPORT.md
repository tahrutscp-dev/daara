# Starfish backtests — proof before promises

Provider: openai-compatible (deepseek-chat), run 2026-12-22T06:03:03.497046+00:00

## Method

Outcome was hidden from the simulation; inputs as they stood at launch. Each simulation takes minutes.

## Honest limits

Small sample. Actual totals measured over a longer window than 7 days. Direction is a rough signal, not precision. Mock numbers prove plumbing, not accuracy. Predictions are simulations, not validated probabilities.

## Results

| Case | Launched | Predicted day 7 | Actual total (as of) | Direction predicted/actual | Day-7 error |
|------|----------|-----------------|----------------------|---------------------------|-------------|
| autogpt | 2023-03-30 | 250000 | 170000 (2026-12-15) | viral/viral | — |
| awesome | 2014-07-11 | 364500 | 365000 (2026-12-19) | viral/viral | — |
| build-your-own-x | 2018-05-23 | 171000 | 415000 (2026-12-19) | viral/viral | — |
| coding-interview-university | 2016-06-05 | 250000 | 335000 (2026-12-19) | viral/viral | — |
| developer-roadmap | 2017-03-01 | 450000 | 345000 (2026-12-19) | viral/viral | — |
| free-programming-books | 2013-10-12 | 1800000 | 385000 (2026-12-19) | viral/viral | — |
| langchain | 2022-10-17 | 682500 | 115000 (2026-12-15) | viral/viral | — |
| ollama | 2023-07-06 | 450000 | 155000 (2026-12-15) | viral/viral | — |
| shadcn-ui | 2023-01-20 | 180000 | 85000 (2026-12-15) | viral/viral | — |
| starfish-self | 2026-12-15 | 11640 | 0 (2026-12-15) | viral/flat | — |
| the-art-of-command-line | 2015-05-01 | 450000 | 165000 (2026-12-19) | viral/viral | — |
| whisper | 2022-09-21 | 850000 | 78000 (2026-12-15) | viral/viral | — |

## Case hooks

### autogpt
AutoGPT is the fastest-growing 'star it, don't run it' repo in AI: 250k stars built on a claim ('fully autonomous') that every developer immediately translates into 'unsandboxed while-loop with a token budget' — the spread angle is to own that tension explicitly and become the reference for safe autonomous agents rather than the cautionary tale. — The demo loops of an agent reasoning out loud, searching the web, and writing its own prompts went viral on Twitter and drove a wave of agent experiments.
Source: Approximate public GitHub star count as of 2026-12-15; recorded from public repo page knowledge, not scraped. Day 1/3/7 curve not recorded, so no curve error is scored for this case.

### awesome
Curation is the product: sell awesome as a maintained quality standard and inclusion gate, not a link directory — the gatekeeping is what makes it the internet's sanest index. — It created a genre: thousands of awesome lists followed the format, and every one of them linked back to the original index.
Source: Approximate public GitHub star count as of late 2026; recorded from public repo page knowledge, not scraped. Day 1/3/7 curve not recorded, so no curve error is scored for this case.

### build-your-own-x
The strongest spread angle is not "learn to code" but "the internet's canonical map of build-from-scratch tutorials" — a single bookmarkable index that turns everyday tools (Git, Redis, Docker, a shell) into a curriculum, riding the durable anti-framework-churn sentiment while explicitly owning link rot as a trust feature. — The list format was endlessly shareable and bookmarkable; every 'build your own' tutorial published anywhere pointed back to it.
Source: Approximate public GitHub star count as of late 2026; recorded from public repo page knowledge, not scraped. Day 1/3/7 curve not recorded, so no curve error is scored for this case.

### coding-interview-university
It's not a curriculum, it's a receipt — the checkboxes and ordering prove one self-taught dev actually finished this path into a big-tech job, which is why it keeps getting passed around. — The personal story plus the checkbox-complete syllabus made it the plan self-taught developers adopted as their own, and progress posts kept it circulating for years.
Source: Approximate public GitHub star count as of late 2026; recorded from public repo page knowledge, not scraped. Day 1/3/7 curve not recorded, so no curve error is scored for this case.

### developer-roadmap
Position the roadmaps as a map of the territory, not a checklist to finish — the one reframe that turns the community's biggest criticism into the repo's clearest promise. — The visual charts answered a question every learner Googles; the roadmaps became the default link shared whenever someone asked what to learn next.
Source: Approximate public GitHub star count as of late 2026; recorded from public repo page knowledge, not scraped. Day 1/3/7 curve not recorded, so no curve error is scored for this case.

### free-programming-books
The strongest spread angle: this is the rare 'awesome list' that survives because humans prune it — spread the maintenance discipline (dead-link sweeps, by-language curation), not the star count, because the star count is already everyone's first sentence and the maintenance is what nobody else can claim. — It became the default answer to 'where can I learn this for free' — a list so useful that contributing to it became a first open-source contribution for thousands of developers.
Source: Approximate public GitHub star count as of late 2026; recorded from public repo page knowledge, not scraped. Day 1/3/7 curve not recorded, so no curve error is scored for this case.

### langchain
The strongest spread angle is 'one interface, any model' — lead with a side-by-side demo of the same chain running unchanged on OpenAI, Anthropic, and local models, making provider-switching the headline proof rather than a footnote promise. — The abstraction layer arrived just as engineers needed a common way to stitch together prompts, retrieval, memory, and tools, becoming the default framework for early LLM applications.
Source: Approximate public GitHub star count as of 2026-12-15; recorded from public repo page knowledge, not scraped. Day 1/3/7 curve not recorded, so no curve error is scored for this case. Launch date approximate to first public code release.

### ollama
The one-command local LLM runner that turns a weekend of quantization yak-shaving into a single binary — the abstraction everyone was waiting for before they'd trust local inference on real hardware. — The polished one-command local model experience and broad model library made it a default tool for developers who wanted local inference without setup friction.
Source: Approximate public GitHub star count as of 2026-12-15; recorded from public repo page knowledge, not scraped. Day 1/3/7 curve not recorded, so no curve error is scored for this case.

### shadcn-ui
Own your UI: copy-paste components end years of fighting node_modules overrides, breaking changes, and opinionated defaults — with Radix accessibility and Tailwind styling included for free. — The copy-paste ownership model and beautiful, accessible defaults made it the go-to component starting point for React and Tailwind projects.
Source: Approximate public GitHub star count as of 2026-12-15; recorded from public repo page knowledge, not scraped. Day 1/3/7 curve not recorded, so no curve error is scored for this case. Launch date approximate to first public code release.

### starfish-self
Publish-your-own-forecast accountability: Starfish is the rare launch that pre-registers its own day 1/3/7 star curve before shipping, turning the README into a falsifiable public scoreboard — the timestamped miss is the product, not the 15-dimension cards. — Pending
Source: Outcome pending. Prediction runs before launch, published timestamped, scored day 1/3/7 in public. No outcome yet.

### the-art-of-command-line
The one-page promise is the product: position it as the highest-value-per-minute reference an engineer can finish today and still use in year ten — curation, not completeness, is the moat against every 400-page book and every man page. — One page, zero setup, immediately useful — it became the link senior engineers send juniors, and translations multiplied its reach.
Source: Approximate public GitHub star count as of late 2026; recorded from public repo page knowledge, not scraped. Day 1/3/7 curve not recorded, so no curve error is scored for this case.

### whisper
The size ladder is the spread engine: tiny/base run on a laptop CPU with no API key, which turns Whisper from a benchmark into a weekend side-project — but the same ladder creates a trust gap, because 'robust' and 'multilingual' are asserted without WER numbers on noisy, accented audio, and 680k hours of scraped audio invites consent and licensing objections that the README never answers. — The model's accuracy and ease of use made it the default open speech-to-text tool, with many projects building on it.
Source: Approximate public GitHub star count as of 2026-12-15; recorded from public repo page knowledge, not scraped. Day 1/3/7 curve not recorded, so no curve error is scored for this case.


Summary: 12 cases, 11 direction matches, mean day-7 absolute % error: n/a.
