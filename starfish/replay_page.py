from __future__ import annotations

import html

from .page import FAVICON_HREF
from .share_card import meta_tags, render_share_links_html
from .urls import url as app_url


def _esc(value):
    if value is None:
        return ""
    return html.escape(str(value))


def _esc_or(value, default="not recorded"):
    if value is None:
        return default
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


def _fmt_num(value, default="not recorded"):
    if value is None:
        return default
    try:
        f = float(value)
        if f.is_integer():
            return f"{int(f):,}"
        return f"{f:,.2f}"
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


def _is_demo(result, transcript):
    if not isinstance(result, dict):
        return False

    if result.get("demo"):
        return True

    try:
        if str(result.get("status", "")).strip().lower() == "demo":
            return True
    except Exception:
        pass

    if isinstance(transcript, dict):
        try:
            stamp = str(transcript.get("stamp", "")).strip().upper()
            if stamp == "DEMO":
                return True
        except Exception:
            pass

    return False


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


def render_replay_page(result: dict | None = None, run_id: str = "") -> str:
    if result is None or not isinstance(result, dict):
        result = {}

    meta = result.get("metadata")
    if not isinstance(meta, dict):
        meta = {}

    transcript = meta.get("transcript")
    if not isinstance(transcript, dict):
        transcript = result.get("transcript")
    if not isinstance(transcript, dict):
        transcript = {}

    run_id_s = str(run_id or "")
    if not run_id_s:
        run_id_s = str(result.get("run_id") or result.get("id") or "")

    pack = result.get("pack")
    agent_count = result.get("agent_count")
    status = result.get("status")
    curve = result.get("curve")
    hook = result.get("hook")
    killer_comment = result.get("killer_comment")
    demo = _is_demo(result, transcript)

    agents = transcript.get("agents")
    if not isinstance(agents, list):
        agents = []

    turns = transcript.get("turns")
    if not isinstance(turns, list):
        turns = []

    day_summaries = transcript.get("day_summaries")
    if not isinstance(day_summaries, list):
        day_summaries = []

    parts = []
    parts.append("<!doctype html>")
    parts.append('<html lang="en">')
    parts.append("<head>")
    parts.append('  <meta charset="utf-8">')
    parts.append('  <meta name="viewport" content="width=device-width, initial-scale=1">')
    parts.append("  <title>Run replay — Daara by TAHRU</title>")
    parts.append(f'  <link rel="icon" href="{_esc(FAVICON_HREF)}">')
    _card_url = app_url(f"/runs/{run_id_s}/card.svg") if run_id_s else ""
    parts.append("  " + meta_tags(
        "Run replay — Daara by TAHRU",
        "Will it go viral? Read the simulated launch argument day by day.",
        image_url=_card_url,
    ))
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
    parts.append('<div class="brand-name">Daara</div>')
    parts.append("</div>")
    parts.append("</div>")
    parts.append('<nav class="nav">')
    parts.append('<a href="/">Home</a>')
    parts.append('<a class="active" href="/run">Run</a>')
    parts.append('<a href="/backtests">Backtests</a>')
    parts.append("</nav>")
    parts.append("</div>")
    parts.append("</header>")

    parts.append('<div class="container">')
    parts.append("<h1>Run replay</h1>")

    if result.get("persist_failed"):
        parts.append(
            '<div class="banner demo-banner">This run could not be saved. '
            "It will not appear in your history.</div>"
        )

    if run_id_s:
        parts.append(f'<p class="lede">Run ID: <code>{_esc(run_id_s)}</code></p>')

    if run_id_s:
        parts.append(render_share_links_html(result, app_url(f"/runs/{run_id_s}/replay")))

    if not transcript:
        parts.append('<div class="empty-state">')
        parts.append("<h2>No transcript for this run yet</h2>")
        parts.append(
            "<p>There is no replayable transcript available for this run. "
            "Please check back after the run produces argument turns.</p>"
        )
        parts.append("</div>")
    else:
        if demo:
            parts.append(
                '<div class="banner demo-banner">DEMO STAMP — This is a demonstration run, not live account data.</div>'
            )

        parts.append('<div class="banner run-banner summary">')
        summary_bits = []

        if run_id_s:
            summary_bits.append(f"<strong>Run ID:</strong> {_esc(run_id_s)}")
        if pack is not None:
            summary_bits.append(f"<strong>Pack:</strong> {_esc(pack)}")
        if agent_count is not None:
            summary_bits.append(f"<strong>Agents:</strong> {_fmt_int(agent_count)}")
        if status is not None:
            summary_bits.append(f"<strong>Status:</strong> {_esc(status)}")

        score = meta.get("convergence_score")
        direction = meta.get("convergence_direction")
        score_stamp = meta.get("convergence_stamp")
        if score_stamp is None:
            score_stamp = meta.get("stamp")

        convergence_bits = []
        if score is not None:
            convergence_bits.append(f"score {_fmt_num(score)}")
        if direction is not None:
            convergence_bits.append(f"direction {_esc(direction)}")
        if score_stamp is not None:
            convergence_bits.append(f"stamp {_esc(score_stamp)}")

        if convergence_bits:
            summary_bits.append("Convergence: " + "; ".join(convergence_bits))
        else:
            summary_bits.append("Convergence score not recorded")

        parts.append(" &nbsp; ".join(summary_bits))
        parts.append("</div>")

        parts.append("<h2>Curve</h2>")
        if isinstance(curve, list):
            curve_label = meta.get("curve_label")
            if not isinstance(curve_label, str) or not curve_label:
                curve_label = "Value"
            parts.append('<div class="table-wrap"><table>')
            parts.append("<thead><tr><th>Day</th><th>")
            parts.append(_esc(curve_label))
            parts.append("</th></tr></thead><tbody>")
            for day in (1, 3, 7):
                value = _find_day_value(curve, day)
                parts.append(f"<tr><td>Day {day}</td><td>{_fmt_num(value)}</td></tr>")
            parts.append("</tbody></table></div>")
        else:
            parts.append('<p class="note">No curve data recorded.</p>')

        parts.append("<h2>Hook and killer comment</h2>")
        parts.append('<div class="case-details">')
        parts.append('<div class="case-detail"><h3>Hook</h3><p>')
        parts.append(_esc_or(hook))
        parts.append("</p></div>")
        parts.append('<div class="case-detail"><h3>Killer comment</h3><p>')
        parts.append(_esc_or(killer_comment))
        parts.append("</p></div>")
        parts.append("</div>")

        parts.append("<h2>Layer mix</h2>")
        agent_layers = meta.get("agent_layers")
        if isinstance(agent_layers, dict):
            sector = agent_layers.get("sector")
            general = agent_layers.get("general")
            parts.append('<div class="case-details">')
            parts.append('<div class="case-detail"><h3>Sector</h3><p>')
            parts.append(_fmt_int(sector))
            parts.append("</p></div>")
            parts.append('<div class="case-detail"><h3>General</h3><p>')
            parts.append(_fmt_int(general))
            parts.append("</p></div>")
            parts.append("</div>")
        else:
            parts.append('<p class="note">No layer mix counts recorded.</p>')

        note = transcript.get("note")
        if note is not None and str(note).strip():
            parts.append('<div class="banner run-banner">')
            parts.append("<strong>Note (derived from the turns):</strong> ")
            parts.append(_esc(note))
            parts.append("</div>")

        parts.append("<h2>Agent cards</h2>")
        if agents:
            display_agents = agents[:60]
            if len(agents) > 60:
                parts.append(
                    f'<p class="note">Showing first 60 of {_fmt_int(len(agents))} agent cards.</p>'
                )
            parts.append('<div class="case-details">')
            for agent in display_agents:
                if not isinstance(agent, dict):
                    continue
                agent_id = _esc_or(agent.get("id"), "unknown")
                archetype = _esc_or(agent.get("archetype"), "unknown")
                card = agent.get("card")

                parts.append('<div class="case-detail">')
                parts.append(f"<h3>{archetype} — {agent_id}</h3>")
                if isinstance(card, dict) and card:
                    parts.append('<div class="table-wrap"><table>')
                    parts.append(
                        "<thead><tr><th>Dimension</th><th>Value</th></tr></thead><tbody>"
                    )
                    for key, value in card.items():
                        parts.append(f"<tr><td>{_esc(key)}</td><td>{_esc(value)}</td></tr>")
                    parts.append("</tbody></table></div>")
                else:
                    parts.append("<p>No card details recorded.</p>")
                parts.append("</div>")
            parts.append("</div>")
        else:
            parts.append('<div class="empty-state">No agent cards recorded for this run.</div>')

        parts.append("<h2>Day-by-day argument</h2>")

        day_summary_map = {}
        for summary in day_summaries:
            if not isinstance(summary, dict):
                continue
            try:
                day_num = int(float(summary.get("day")))
            except (TypeError, ValueError):
                day_num = None
            if day_num is not None:
                day_summary_map[day_num] = summary

        turns_by_day = {}
        for turn in turns:
            if not isinstance(turn, dict):
                continue
            action = str(turn.get("action", "")).strip().lower()
            text = turn.get("text")
            if action not in ("share", "comment", "pushback"):
                continue
            if not text:
                continue
            try:
                day_num = int(float(turn.get("day")))
            except (TypeError, ValueError):
                continue
            turns_by_day.setdefault(day_num, []).append(turn)

        for day in range(1, 8):
            parts.append(f"<h3>Day {day}</h3>")

            summary = day_summary_map.get(day)
            if isinstance(summary, dict):
                summary_bits = []
                exposed = summary.get("exposed")
                primary = summary.get("primary")
                secondary = summary.get("secondary")
                sentiment = summary.get("sentiment")
                comments = summary.get("comments")
                notable_comments = summary.get("notable_comments")

                if exposed is not None:
                    summary_bits.append(f"Exposed: {_esc(exposed)}")
                if primary is not None:
                    summary_bits.append(f"Primary: {_esc(primary)}")
                if secondary is not None:
                    summary_bits.append(f"Secondary: {_esc(secondary)}")
                if sentiment is not None:
                    summary_bits.append(f"Sentiment: {_esc(sentiment)}")
                if comments is not None:
                    summary_bits.append(f"Comments: {_esc(comments)}")
                if notable_comments is not None:
                    summary_bits.append(f"Notable comments: {_esc(notable_comments)}")

                if summary_bits:
                    parts.append('<p class="note">' + " | ".join(summary_bits) + "</p>")
                else:
                    parts.append('<p class="note">No day summary details recorded.</p>')
            else:
                parts.append('<p class="note">No day summary recorded for this day.</p>')

            day_turns = turns_by_day.get(day, [])
            if day_turns:
                if len(day_turns) > 120:
                    shown_turns = day_turns[:120]
                    parts.append(
                        f'<p class="note">Showing first 120 of {_fmt_int(len(day_turns))} text turns for day {day}.</p>'
                    )
                else:
                    shown_turns = day_turns

                parts.append('<div class="table-wrap"><table>')
                parts.append(
                    "<thead><tr><th>Action</th><th>Agent</th><th>Layer</th><th>Text</th></tr></thead><tbody>"
                )
                for turn in shown_turns:
                    action = _esc_or(turn.get("action"), "unknown")
                    turn_agent_id = _esc_or(turn.get("agent_id", turn.get("id")), "unknown")
                    turn_archetype = _esc_or(turn.get("archetype"), "unknown")
                    layer = _esc_or(turn.get("layer"), "unknown")
                    text = _esc(turn.get("text"))
                    parts.append(
                        f"<tr><td>{action}</td><td>{turn_agent_id} ({turn_archetype})</td>"
                        f"<td>{layer}</td><td>{text}</td></tr>"
                    )
                parts.append("</tbody></table></div>")
            else:
                parts.append(
                    '<p class="note">No share, comment, or pushback text turns recorded for this day.</p>'
                )

    parts.append("</div>")

    parts.append('<footer class="site-footer">')
    parts.append('<div class="footer-inner">')
    parts.append("<div>TAHRU / Daara</div>")
    parts.append("<div>Byline: W. T. McKnight, FRTSA, TAHRU</div>")
    parts.append("</div>")
    parts.append("</footer>")

    parts.append("</body>")
    parts.append("</html>")

    return "\n".join(parts)
