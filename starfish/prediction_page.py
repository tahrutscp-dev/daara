import html

try:
    from .page import FAVICON_HREF
except Exception:
    FAVICON_HREF = "/static/favicon.ico"


def _esc(value):
    if value is None:
        return ""
    return html.escape(str(value))


def _maybe(value, fallback="—"):
    if value is None:
        return fallback
    text = str(value)
    return text if text.strip() else fallback


def _get_first_key(mapping, keys):
    if not isinstance(mapping, dict):
        return None
    for key in keys:
        if key in mapping:
            return mapping[key]
    return None


def _render_curve_row(day_label, day_key, curve, actuals):
    curve = curve if isinstance(curve, dict) else {}
    actuals = actuals if isinstance(actuals, dict) else {}
    predicted = _get_first_key(curve, [day_key, day_key.replace("_", ""), day_key.replace("_", "-")])
    actual = _get_first_key(actuals, [day_key, day_key.replace("_", ""), day_key.replace("_", "-")])
    predicted_display = _maybe(predicted, "—")
    actual_display = _maybe(actual, "—")
    return (
        "<tr><td>"
        + _esc(day_label)
        + "</td><td>"
        + _esc(predicted_display)
        + "</td><td>"
        + _esc(actual_display)
        + "</td></tr>"
    )


def render_prediction_page(prediction=None):
    if isinstance(prediction, dict):
        published = prediction.get("published", prediction.get("date_published"))
        published_display = _maybe(published, "not yet published")
        stamp = prediction.get("stamp", prediction.get("score_stamp", "PENDING"))
        stamp_display = _maybe(stamp, "PENDING")
        curve = prediction.get("curve", {})
        actuals = prediction.get("actuals", prediction.get("actual", {}))
        show_prediction = True
    else:
        published_display = "not yet published"
        stamp_display = "PENDING"
        curve = {}
        actuals = {}
        show_prediction = False

    if show_prediction:
        prediction_section = (
            '<section class="prediction">'
            + '<p>Date published: <span>'
            + _esc(published_display)
            + '</span></p>'
            + '<p>Score stamp: <strong>'
            + _esc(stamp_display)
            + '</strong></p>'
            + '<table><thead><tr><th>Day</th><th>Predicted</th><th>Actual</th></tr></thead><tbody>'
            + _render_curve_row("1", "day_1", curve, actuals)
            + _render_curve_row("3", "day_3", curve, actuals)
            + _render_curve_row("7", "day_7", curve, actuals)
            + '</tbody></table>'
            + '</section>'
        )
    else:
        prediction_section = (
            '<section class="status">'
            + '<p>Prediction publishes before launch.</p>'
            + '<table><thead><tr><th>Day</th><th>Predicted</th><th>Actual</th></tr></thead><tbody>'
            + _render_curve_row("1", "day_1", curve, actuals)
            + _render_curve_row("3", "day_3", curve, actuals)
            + _render_curve_row("7", "day_7", curve, actuals)
            + '</tbody></table>'
            + '<p>Score stamp: <strong>PENDING</strong></p>'
            + '<p>Date published: <span>not yet published</span></p>'
            + '</section>'
        )

    favicon_href = _esc(FAVICON_HREF)

    return (
        "<!DOCTYPE html>"
        + '<html lang="en">'
        + "<head>"
        + '<meta charset="utf-8">'
        + "<title>Starfish predicts itself — Starfish by TAHRU</title>"
        + '<link rel="icon" href="' + favicon_href + '">'
        + '<meta name="description" content="Starfish predicts its own launch, published before launch day. Meet, fall short, or beat it in public.">'
        + '<meta property="og:title" content="Starfish predicts itself — Starfish by TAHRU">'
        + '<meta property="og:description" content="The prediction publishes before launch. Then we meet it, fall short, or beat it in public.">'
        + '<meta property="og:type" content="website">'
        + '<meta name="twitter:card" content="summary_large_image">'
        + '<meta name="twitter:title" content="Starfish predicts itself — Starfish by TAHRU">'
        + '<meta name="twitter:description" content="The prediction publishes before launch. Then we meet it, fall short, or beat it in public.">'
        + "<style>"
        + "body{background:#0f172a;color:#e2e8f0;font-family:system-ui,sans-serif;margin:0;padding:0;line-height:1.5}"
        + "a{color:#2dd4bf;text-decoration:none}"
        + "header{max-width:960px;margin:0 auto;padding:1rem}"
        + ".brand{font-size:1.5rem;font-weight:700;color:#2dd4bf}"
        + ".breadcrumb{color:#94a3b8;font-size:.9rem;margin:.25rem 0 1rem}"
        + "nav a{color:#e2e8f0;margin-right:1rem;padding:.25rem 0;border-bottom:2px solid transparent}"
        + "nav a.active{color:#2dd4bf;border-bottom-color:#2dd4bf}"
        + "main{max-width:960px;margin:0 auto;padding:1rem}"
        + "h1{font-size:2rem;color:#f8fafc}"
        + ".lede{font-size:1.1rem;color:#cbd5e1}"
        + "table{border-collapse:collapse;width:100%;max-width:420px;margin:1rem 0}"
        + "th,td{border:1px solid #334155;padding:.5rem;text-align:left}"
        + "th{background:#1e293b;color:#2dd4bf}"
        + "section{margin:2rem 0}"
        + "footer{max-width:960px;margin:0 auto;padding:1rem;border-top:1px solid #334155;color:#94a3b8}"
        + "</style>"
        + "</head>"
        + "<body>"
        + "<header>"
        + '<div class="brand">Starfish by TAHRU</div>'
        + '<div class="breadcrumb">tahru.com / starfish</div>'
        + "<nav>"
        + '<a href="/">Home</a>'
        + '<a href="/run">Run</a>'
        + '<a href="/backtests">Backtests</a>'
        + '<a href="/prediction" class="active">Prediction</a>'
        + "</nav>"
        + "</header>"
        + "<main>"
        + "<h1>Starfish predicts itself</h1>"
        + '<p class="lede">We run Starfish on Starfish, publish the prediction timestamped before launch day, then meet it, fall short, or beat it in public.</p>'
        + prediction_section
        + '<section class="method-note">'
        + "<h2>Method note</h2>"
        + "<p>Starfish simulates the first seven days using hundreds of AI agents and fifteen-dimension cards. The published prediction includes the day 1/3/7 curve, top viral hook, three changes, and killer comment. This page keeps the public score.</p>"
        + "</section>"
        + '<section class="limits">'
        + "<h2>Honest limits</h2>"
        + "<p>Starfish is a simulation, not a validated probability forecast. One launch is one data point. We show honest numbers good or bad.</p>"
        + "</section>"
        + "</main>"
        + "<footer>"
        + "<p>By W. T. McKnight, FRTSA, TAHRU</p>"
        + "<p>starfish@tahru.com</p>"
        + "</footer>"
        + "</body>"
        + "</html>"
    )
