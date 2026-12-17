# Vault API

Starfish by TAHRU uses a hosted vault service for the convergence score. This repo owns only the boundary: request shapes, response shapes, auth, rate limits, and the open-side client skeleton. The vault service itself is separate and private.

Results from the vault carry no method. A response says what the score is, never why the score is what it is.

## The wall

What crosses the vault boundary:

- `POST /v1/score` request fields: `pack_slug`, `agent_count`, `curve`, `day_summaries`, `reachable_audience`, `seed`.
- Response fields: `convergence_score`, `direction`, `stamp`, optional `usage`.
- Bearer API key for service-to-service calls.
- Versioned endpoint path `/v1/...`.
- Short, safe error objects.

What never crosses:

- Method weights, parameters, or implementation details.
- Training data, prompts, or internal scoring logic.
- API keys in plaintext in this repo, logs, or client error messages.
- Raw vault response bodies verbatim beyond a short, scrubbed excerpt in client errors.
- Any description of how the vault calculates a score.

## The flow

1. User input (repo/README/idea or pack inputs).
2. Pack variables chosen for the selected pack.
3. Agents simulate seven days (AI tokens: user's own key, or TAHRU's tokens on Pro).
4. Curve aggregated (day 1/3/7).
5. ONE vault score call per run — not per agent; 250 agents still one call; a 1,000-call pack is 1,000 runs.
6. Score + direction return from the vault.
7. Result/report written with its stamp (vault stamp, LOCAL BASIC, or DEMO).

The equation lies after the agents finish, scoring the finished curve, never inside agent turns. Calling the API reveals nothing about the calculation.

Pricing examples only, undecided. Examples floated: five bucks per thousand calls, even a dollar per thousand. No price promised.

## Endpoints

Base URL is provided by the environment variable `STARFISH_VAULT_URL`. All URLs below are appended to that base.

### POST /v1/score

Requests a convergence score for a run. This endpoint is authenticated and rate limited.

Request JSON:

```json
{
  "pack_slug": "example-pack",
  "agent_count": 120,
  "curve": [[0, 10], [1, 55], [2, 90]],
  "day_summaries": [{"day": 0, "viral": true}],
  "reachable_audience": 10000,
  "seed": 42
}
```

Field notes:

- `curve` is a list of `[day, value]` pairs. The client converts its internal tuple shape to this list shape.
- `day_summaries` is a list of summary objects, normally empty unless the caller supplies them.
- `reachable_audience` defaults to `10000` in the open client.
- `seed` defaults to `42`.

Response `200`:

```json
{
  "convergence_score": 0.62,
  "direction": "viral",
  "stamp": "VAULT DEMO",
  "usage": {"requests_remaining": 97}
}
```

`direction` is one of:

- `viral`
- `steady`
- `flat`

`convergence_score` is always a number from `0.0` to `1.0` inclusive.

The open client sets `source="vault"` on the parsed response. The API does not need to echo a source field, but it may do so.

### GET /v1/health

Returns service health. Not intended to carry scoring data.

Response `200`:

```json
{
  "status": "ok",
  "service": "tahru-starfish-vault",
  "version": "v1"
}
```

### GET /v1/usage

Returns usage information for the current vault key.

Response `200`:

```json
{
  "requests_remaining": 97,
  "window": "hour",
  "tier": "pro"
}
```

## Tiers

| Tier | Network | Source | Stamp |
| --- | --- | --- | --- |
| Hosted free (tahru.com) | Yes | `vault` or fallback | Vault stamp or `LOCAL BASIC (vault unavailable)` |
| Pro hosted | Yes | `vault` or fallback | Vault stamp or `LOCAL BASIC (vault unavailable)` |
| API paid (fork/self-host) | Yes | `vault` or fallback | Vault stamp or `LOCAL BASIC (vault unavailable)` |
| Self-hosted no key | No | `local_basic` | `LOCAL BASIC` |
| Mock (tests/demo) | No | `mock` | `DEMO` |

Hosted free on tahru.com calls the vault and gets the real
convergence score, rate limited; TAHRU covers the calls,
because a score call is just data. Pro hosted calls the
vault with higher limits. Forks and self-hosted copies run
local basic, labeled `LOCAL BASIC`, until they buy an API
key. The line: our house, free with the heart; your house,
key costs money.

Calling the API reveals nothing about the calculation. The
heart stays vaulted in every tier; a response says what the
score is, never how it was calculated. If a vault call
fails, the open client falls back to local basic and labels
the result `LOCAL BASIC (vault unavailable)`.

API access is tokenized as call packs. A paid API key
carries a call balance; each score call spends one token,
the usage endpoint reports remaining calls, and buying
another pack refills the balance. Example only: a thousand
calls for five bucks. Exact pricing is decided later; no
price is promised.

Abuse controls are unchanged: per-key rate limits,
revocable keys, and no key sharing.

## Auth

- Auth is a bearer API key sent as:

```
Authorization: Bearer <STARFISH_VAULT_KEY>
```

- The key must be server-side only.
- The open client reads `STARFISH_VAULT_KEY` from the environment.
- The client redacts the key from its `repr` and from error messages.
- The vault service must never log the raw key.

## Rate limits and abuse rules

- `POST /v1/score` is rate limited per key.
- `429` responses must include a structured error shape and may include a `Retry-After` header.
- The open client retries `429` and `5xx` responses up to two extra attempts with a small backoff.
- Other `4xx` responses are not retried and raise immediately in the client.
- Abuse rules:
  - No key sharing.
  - No scraping or reverse engineering.
  - Keys are for the named service only.
  - The vault service may disable a key that exceeds the plan limits.

## Versioning

- The path begins with `/v1`.
- Additive changes are allowed without changing the path.
- Breaking changes require a new version path, for example `/v2`.
- The open client is pinned to `/v1`.

## Error shape

All non-success vault responses should use this shape:

```json
{
  "error": {
    "code": "rate_limit_exceeded",
    "message": "Rate limit exceeded. Try again in 34s."
  }
}
```

The open client may use a short scrubbed excerpt from `error.message`, but it must never include raw response bodies verbatim beyond that short excerpt. It must also redact the key and bearer token.

## Cloud Run deployment shape

The vault service will be deployed separately as:

- Service name: `tahru-starfish-vault`
- Repository: separate private repo, added later
- Platform: Cloud Run
- Secret storage: Secret Manager
- Environment variables:
  - `STARFISH_VAULT_KEY` from Secret Manager, server-side only
  - Vault service configuration as needed
- The open repo never contains the vault key or vault method details.
- The open repo only knows the base URL and key env vars needed to call the service.

## Results carry no method

A `ScoreResponse` only carries:

- `convergence_score`
- `direction`
- `source`
- optional `stamp`
- optional `usage`

There is no field for weights, parameters, confidence, explanation, or method name. The open repo must not add one.
