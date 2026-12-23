from __future__ import annotations

import html
from datetime import datetime

from .page import FAVICON_HREF


def _esc(value):
    if value is None:
        return ""
    return html.escape(str(value))


def _fmt_int(value, default="not recorded"):
    if value is None:
        return default
    try:
        n = int(value)
        return f"{n:,}"
    except (TypeError, ValueError):
        try:
            n = int(float(str(value)))
            return f"{n:,}"
        except (TypeError, ValueError):
            return html.escape(str(value))


def _fmt_pct(value, default="not recorded"):
    if value is None:
        return default
    try:
        p = float(value)
        return f"{p:,.1f}%"
    except (TypeError, ValueError):
        return html.escape(str(value))


def _find_day_value(curve, target_day):
    if not isinstance(curve, list):
        return None
    for point in curve:
        if not isinstance(point, dict):
            continue
        day = point.get("day")
        try:
            if int(float(day)) == target_day:
                return point.get("value")
        except (TypeError, ValueError):
            continue
    return None


def _run_date(value):
    if value is None:
        return "unknown date"
    text = str(value)
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00")).date().isoformat()
    except ValueError:
        return text.split("T")[0] if "T" in text else text


_STYLE = """
* { box-sizing: border-box; }
html { color-scheme: dark; }
body {
  margin: 0;
  background: #0b1220;
  color: #e6edf3;
  font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
  line-height: 1.5;
}
a { color: #2dd4bf; text-decoration: none; }
a:hover { text-decoration: underline; }
.container {
  max-width: 1080px;
  margin: 0 auto;
  padding: 32px 24px 64px;
}
.site-header {
  position: sticky;
  top: 0;
  z-index: 10;
  background: rgba(11, 18, 32, 0.94);
  border-bottom: 1px solid rgba(45, 212, 175, 0.22);
  backdrop-filter: blur(10px);
}
.header-inner {
  max-width: 1080px;
  margin: 0 auto;
  padding: 14px 24px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20px;
  flex-wrap: wrap;
}
.brand {
  display: flex;
  align-items: center;
  gap: 10px;
  color: #e6edf3;
  font-weight: 700;
}
.brand svg { display: block; }
.breadcrumb {
  color: #9aa8b8;
  font-size: 0.85rem;
  font-weight: 400;
}
.brand-name { font-weight: 700; white-space: nowrap; }
.brand-text { display: flex; flex-direction: column; line-height: 1.25; }
.nav {
  display: flex;
  flex-wrap: wrap;
  gap: 14px;
}
.nav a { color: #9aa8b8; }
.nav a:hover { color: #2dd4bf; }
.nav a.active { color: #2dd4bf; font-weight: 600; }
h1 {
  font-size: clamp(2rem, 5vw, 3.4rem);
  line-height: 1.1;
  margin: 0 0 16px;
}
h2 {
  margin-top: 2.2rem;
  margin-bottom: 0.6rem;
}
p { margin: 0.5rem 0 1rem; }
.lede {
  max-width: 760px;
  font-size: 1.15rem;
}
.note, .limits { max-width: 820px; }
.note p, .limits p { color: #cbd5e1; }
.banner {
  border: 1px solid rgba(45, 212, 175, 0.22);
  border-radius: 12px;
  padding: 14px 18px;
  margin: 24px 0 16px;
  font-size: 1.05rem;
}
.run-banner { background: rgba(45, 212, 175, 0.08); }
.demo-banner {
  background: rgba(239, 68, 68, 0.15);
  border-color: rgba(239, 68, 68, 0.4);
  color: #fecaca;
  font-weight: 700;
}
.summary { color: #e6edf3; }
.reading-note { color: #cbd5e1; max-width: 860px; }
.table-wrap {
  overflow-x: auto;
  border: 1px solid rgba(45, 212, 175, 0.22);
  border-radius: 12px;
  margin: 20px 0 30px;
}
table {
  border-collapse: collapse;
  width: 100%;
  min-width: 860px;
}
th, td {
  border-bottom: 1px solid rgba(45, 212, 175, 0.14);
  padding: 12px 14px;
  text-align: left;
  vertical-align: top;
  font-size: 0.95rem;
}
th {
  background: rgba(45, 212, 175, 0.08);
  color: #9aa8b8;
  font-weight: 600;
}
tbody tr:last-child td { border-bottom: 0; }
.case-details {
  display: grid;
  gap: 18px;
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
  margin-top: 8px;
}
.case-detail {
  border: 1px solid rgba(45, 212, 175, 0.22);
  border-radius: 12px;
  padding: 16px;
}
.case-detail h3 { margin: 0 0 10px; }
.case-detail p { margin: 0.3rem 0; }
.empty-state {
  border: 1px dashed rgba(45, 212, 175, 0.35);
  border-radius: 12px;
  padding: 24px;
  margin: 24px 0;
  background: rgba(45, 212, 175, 0.05);
}
pre {
  background: #0f172a;
  border: 1px solid rgba(45, 212, 175, 0.22);
  border-radius: 8px;
  padding: 14px;
  overflow-x: auto;
}
code {
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", monospace;
  color: #a5f3fc;
}
.site-footer {
  border-top: 1px solid rgba(45, 212, 175, 0.22);
  margin-top: 48px;
}
.footer-inner {
  max-width: 1080px;
  margin: 0 auto;
  padding: 24px;
  color: #9aa8b8;
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: 12px;
}
@media (max-width: 640px) {
  .header-inner { flex-direction: column; align-items: flex-start; }
  .footer-inner { flex-direction: column; }
}
"""


def render_backtests_page(results: dict | None = None) -> str:
    parts = []
    parts.append("<!doctype html>")
    parts.append('<html lang="en">')
    parts.append("<head>")
    parts.append('  <meta charset="utf-8">')
    parts.append('  <meta name="viewport" content="width=device-width, initial-scale=1">')
    parts.append("  <title>Backtests — Daara by TAHRU</title>")
    parts.append(f'  <link rel="icon" href="{_esc(FAVICON_HREF)}">')
    parts.append('  <meta name="description" content="Daara backtests: proof before promises, scored against launches that already happened.">')
    parts.append('  <meta property="og:title" content="Backtests — Daara by TAHRU">')
    parts.append('  <meta property="og:description" content="Proof before promises: simulations scored against launches that already happened.">')
    parts.append('  <meta property="og:type" content="website">')
    parts.append('  <meta name="twitter:card" content="summary_large_image">')
    parts.append('  <meta name="twitter:title" content="Backtests — Daara by TAHRU">')
    parts.append('  <meta name="twitter:description" content="Proof before promises: simulations scored against launches that already happened.">')
    parts.append("  <style>")
    parts.append(_STYLE)
    parts.append("  </style>")
    parts.append("</head>")
    parts.append("<body>")

    parts.append('<header class="site-header">')
    parts.append('<div class="header-inner">')
    parts.append('<div class="brand">')
    parts.append(
        '<svg viewBox="0 0 40 40" aria-hidden="true">'
        '<polygon points="20,2 24,16 38,16 26,26 30,40 20,32 10,40 14,26 2,16 16,16" fill="#2dd4bf"></polygon>'
        "</svg>"
    )
    parts.append('<div class="brand-text">')
    parts.append('<div class="breadcrumb">tahru.com / starfish</div>')
    parts.append('<div class="brand-name">Daara by TAHRU</div>')
    parts.append("</div>")
    parts.append("</div>")
    parts.append('<nav class="nav">')
    parts.append('<a href="/">Home</a>')
    parts.append('<a href="/run">Run</a>')
    parts.append('<a href="/backtests" class="active">Backtests</a>')
    parts.append("</nav>")
    parts.append("</div>")
    parts.append("</header>")

    parts.append('<main class="container">')
    parts.append("<h1>Proof before promises</h1>")
    parts.append(
        '<p class="lede">Daara rehearses launches. Backtests check the rehearsal against launches that already happened. '
        "We take a real launch, hide the outcome, run the simulation on what the world saw at launch, and publish how close it lands. "
        "Honest numbers, good or bad.</p>"
    )


    cases = None
    if isinstance(results, dict):
        cases = results.get("cases") or []

    has_cases = bool(isinstance(cases, list) and cases)

    if not has_cases:
        parts.append('<div class="empty-state">')
        parts.append("<p>No backtest results yet. Run:</p>")
        parts.append("<pre><code>python -m starfish backtest --mock</code></pre>")
        parts.append("</div>")
    else:
        demo = bool(results.get("demo"))
        if demo:
            parts.append('<div class="banner demo-banner">DEMO — mock provider, not a real prediction</div>')
        else:
            provider = results.get("provider") or "Unknown provider"
            model = results.get("model") or "unknown model"
            run_date = _run_date(results.get("generated_at"))
            parts.append(
                f'<div class="banner run-banner">Provider: {_esc(provider)} ({_esc(model)}), run {_esc(run_date)}</div>'
            )

        summary = results.get("summary") or {}
        count = summary.get("count")
        if count is None:
            count = len(cases)
        direction_matches = summary.get("direction_matches")
        mean_abs_pct_error_day7 = summary.get("mean_abs_pct_error_day7")

        summary_text = (
            f"Direction matched {_fmt_int(direction_matches, 'not recorded')} of {_fmt_int(count, 'not recorded')}"
        )
        if results.get("demo"):
            summary_text = "DEMO (mock plumbing check, not accuracy): " + summary_text
        if mean_abs_pct_error_day7 is not None:
            summary_text += f"; mean day-7 error where recorded {_fmt_pct(mean_abs_pct_error_day7)}"
        parts.append(f'<p class="summary">{summary_text}</p>')

        parts.append(
            '<p class="reading-note">Read the direction first. The predicted number is the crowd the launch could reach in its first week; '
            "the actual is the whole life of the repo, years of growth. Different windows, on purpose: "
            "the claim Daara makes is the direction.</p>"
        )
        parts.append('<div class="table-wrap"><table>')
        parts.append("<thead><tr>")
        parts.append(
            '<th>Case (repo)</th><th>Direction — called / actual</th><th>Launched</th>'
            '<th>Predicted reach by day 7</th><th>Actual stars, whole life to date</th><th>Day-7 error</th>'
        )
        parts.append("</tr></thead><tbody>")

        for case in cases:
            if not isinstance(case, dict):
                continue

            repo = case.get("repo") or case.get("slug") or "Unnamed case"
            launch_date = case.get("launch_date") or "not recorded"

            predicted_curve = case.get("predicted_curve")
            predicted_day7 = _find_day_value(predicted_curve, 7)
            predicted_day7_display = _fmt_int(predicted_day7, "not recorded")

            stars_total = case.get("stars_total")
            outcome_as_of = case.get("outcome_as_of")
            if stars_total is not None:
                actual_display = _fmt_int(stars_total)
                if outcome_as_of:
                    actual_display += f" as of {_esc(outcome_as_of)}"
                else:
                    actual_display += " as of not recorded"
            else:
                actual_display = "not recorded"

            predicted_direction = case.get("predicted_direction") or "not recorded"
            actual_direction = case.get("actual_direction") or "not recorded"
            direction_match = case.get("direction_match")
            if direction_match is True:
                match_text = "match"
            elif direction_match is False:
                match_text = "miss"
            else:
                match_text = "not recorded"

            direction_display = f"{_esc(predicted_direction)} / {_esc(actual_direction)} ({match_text})"
            error_pct = case.get("error_pct")
            error_display = _fmt_pct(error_pct, "not recorded")

            parts.append(
                f"<tr><td>{_esc(repo)}</td><td>{direction_display}</td><td>{_esc(launch_date)}</td>"
                f"<td>{predicted_day7_display}</td><td>{actual_display}</td><td>{error_display}</td></tr>"
            )

        parts.append("</tbody></table></div>")

        parts.append('<div class="case-details">')
        for case in cases:
            if not isinstance(case, dict):
                continue

            repo = case.get("repo") or case.get("slug") or "Unnamed case"
            hook = case.get("hook") or "not recorded"
            hook_note = case.get("hook_note") or "not recorded"
            source_note = case.get("source_note") or "not recorded"

            parts.append('<div class="case-detail">')
            parts.append(f"<h3>{_esc(repo)}</h3>")
            parts.append(f"<p><strong>Hook predicted:</strong> {_esc(hook)}</p>")
            parts.append(f"<p><strong>Hook note actual:</strong> {_esc(hook_note)}</p>")
            parts.append(f"<p><strong>Source note:</strong> {_esc(source_note)}</p>")
            parts.append("</div>")
        parts.append("</div>")

    parts.append('<section class="note">')
    parts.append("<h2>Method note</h2>")
    parts.append(
        "<p>Outcome hidden from the simulation; inputs as they stood at launch; simulation takes minutes; predicted curve is day 1/3/7.</p>"
    )
    parts.append("</section>")

    parts.append('<section class="limits">')
    parts.append("<h2>Honest limits</h2>")
    parts.append(
        "<p>Small sample; actual totals are measured months or years after launch, a longer window than seven days, "
        "so direction (viral / steady / flat) is a rough signal, not precision; where the day 1/3/7 curve was not recorded, "
        "no curve error is scored; mock/demo results prove the plumbing, not accuracy; predictions are simulations, not validated probabilities.</p>"
    )
    parts.append("</section>")

    parts.append("</main>")

    parts.append('<footer class="site-footer">')
    parts.append('<div class="footer-inner">')
    parts.append("<div>Daara by TAHRU — W. T. McKnight, FRTSA, TAHRU</div>")
    parts.append("<div>Part of the TAHRU ecosystem at tahru.com.</div>")
    parts.append("</div>")
    parts.append("</footer>")

    parts.append("</body>")
    parts.append("</html>")

    return "".join(parts)