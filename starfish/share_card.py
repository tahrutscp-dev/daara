import html
from urllib.parse import quote


DEFAULT_META = {
    "title": "Starfish by TAHRU — Will it go viral?",
    "description": "Starfish by TAHRU simulates the first seven days of a launch in minutes before you launch.",
}


def _esc(value):
    """Escape a value for safe inclusion in XML/SVG."""
    return html.escape(str(value if value is not None else ""), quote=True)


def _title_case_pack(pack):
    """Return a display-friendly pack label."""
    if pack is None or not str(pack).strip():
        return "Pack"
    value = str(pack).strip()
    common = {
        "github": "GitHub",
        "gitlab": "GitLab",
        "bitbucket": "Bitbucket",
        "producthunt": "Product Hunt",
        "product_hunt": "Product Hunt",
        "hackernews": "Hacker News",
        "hacker_news": "Hacker News",
        "indiehackers": "Indie Hackers",
        "indie_hackers": "Indie Hackers",
        "devto": "DEV Community",
        "dev_to": "DEV Community",
        "linkedin": "LinkedIn",
        "reddit": "Reddit",
        "twitter": "Twitter",
        "x": "X",
        "youtube": "YouTube",
        "tiktok": "TikTok",
        "instagram": "Instagram",
        "facebook": "Facebook",
        "mastodon": "Mastodon",
        "bluesky": "Bluesky",
        "threads": "Threads",
        "pinterest": "Pinterest",
        "substack": "Substack",
        "discord": "Discord",
        "slack": "Slack",
        "telegram": "Telegram",
        "whatsapp": "WhatsApp",
    }
    return common.get(value.lower(), value.title())


def _is_demo(result):
    """Return True when result or metadata marks the run as demo."""
    if not isinstance(result, dict):
        return False
    if result.get("demo") is True:
        return True
    meta = result.get("metadata")
    if isinstance(meta, dict) and meta.get("demo") is True:
        return True
    return False


def _get_hook(result):
    """Return a safe hook string truncated for card display."""
    if not isinstance(result, dict):
        return ""
    hook = result.get("hook")
    if hook is None:
        return ""
    text = str(hook).strip().replace("\r", " ").replace("\n", " ")
    if len(text) > 140:
        text = text[:137].rstrip() + "..."
    return text


def _wrap_text(text, max_chars=58, max_lines=2):
    """Wrap text to simple character-aware lines."""
    if not text:
        return []
    words = text.split()
    lines = []
    current = ""
    for word in words:
        if not current:
            current = word
        elif len(current) + 1 + len(word) <= max_chars:
            current += " " + word
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)

    final = []
    for line in lines:
        while len(line) > max_chars:
            chunk = line[:max_chars].rstrip()
            if not chunk:
                chunk = line[:max_chars]
            final.append(chunk)
            line = line[len(chunk):].lstrip()
        if line:
            final.append(line)

    if len(final) > max_lines:
        final = final[:max_lines]
        final[-1] = final[-1].rstrip() + "..."
    return final


def _get_meta(result):
    """Return metadata dict, always a dict."""
    if not isinstance(result, dict):
        return {}
    meta = result.get("metadata")
    if not isinstance(meta, dict):
        return {}
    return meta


def _get_curve_values(result):
    """Extract day 1/3/7 values as floats or None."""
    values = {1: None, 3: None, 7: None}
    if not isinstance(result, dict):
        return values
    curve = result.get("curve")
    if not isinstance(curve, list):
        return values
    for point in curve:
        if not isinstance(point, dict):
            continue
        try:
            day = int(point.get("day"))
        except (TypeError, ValueError):
            continue
        if day not in (1, 3, 7):
            continue
        raw = point.get("value", point.get("stars"))
        if raw is None:
            values[day] = None
            continue
        try:
            values[day] = float(raw)
        except (TypeError, ValueError):
            values[day] = None
    return values


def _format_metric_value(value):
    """Format a numeric metric for display."""
    if value is None:
        return "—"
    try:
        number = float(value)
        if number != number or number in (float("inf"), float("-inf")):
            return str(value)
        if number.is_integer():
            return str(int(number))
        return f"{number:.2f}".rstrip("0").rstrip(".")
    except (TypeError, ValueError):
        return str(value)


def _get_convergence_parts(result):
    """Return (score_str, direction, stamp) with score formatted to 2 decimals."""
    meta = _get_meta(result)
    score = meta.get("convergence_score")
    direction = meta.get("convergence_direction")
    stamp = meta.get("convergence_stamp")

    score_str = None
    if score is not None:
        try:
            number = float(score)
            if number != number or number in (float("inf"), float("-inf")):
                score_str = None
            else:
                score_str = f"{number:.2f}"
        except (TypeError, ValueError):
            score_str = None

    direction_str = str(direction).strip() if direction else None
    stamp_str = str(stamp).strip() if stamp else None
    return score_str, direction_str, stamp_str


def _convergence_line(score_str, direction, stamp):
    """Build convergence display text."""
    if score_str:
        parts = [f"Convergence {score_str}"]
        if direction:
            parts.append(direction)
        if stamp:
            parts.append(stamp)
        return " · ".join(parts)
    return "Convergence score pending"


def _render_generic_svg(run_id=""):
    """Fallback SVG for missing or malformed runs."""
    run_id = _esc(run_id)
    parts = []
    parts.append('<svg width="1200" height="630" viewBox="0 0 1200 630" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Starfish by TAHRU share card">')
    parts.append('<rect width="1200" height="630" rx="24" fill="#0B1220"/>')
    parts.append('<rect x="0" y="0" width="1200" height="8" fill="#38BDF8"/>')
    parts.append('<text x="80" y="115" font-family="Arial, Helvetica, sans-serif" font-size="56" font-weight="700" fill="#F8FAFC">Run not found</text>')
    parts.append('<text x="80" y="175" font-family="Arial, Helvetica, sans-serif" font-size="24" fill="#94A3B8">Could not render this simulation card.</text>')
    if run_id:
        parts.append(f'<text x="80" y="220" font-family="Arial, Helvetica, sans-serif" font-size="18" fill="#475569">Run ID: {run_id}</text>')
    parts.append('<text x="80" y="585" font-family="Arial, Helvetica, sans-serif" font-size="20" font-weight="600" fill="#F8FAFC">Starfish by TAHRU</text>')
    parts.append('<text x="1120" y="585" font-family="Arial, Helvetica, sans-serif" font-size="16" fill="#94A3B8" text-anchor="end">W. T. McKnight, FRTSA, TAHRU</text>')
    parts.append('</svg>')
    return "".join(parts)


def render_share_card_svg(result, run_id=""):
    """Render a 1200x630 share card SVG from a run result."""
    try:
        if not isinstance(result, dict) or not result:
            return _render_generic_svg(run_id)

        meta = _get_meta(result)
        pack_label_raw = _title_case_pack(result.get("pack"))[:32]
        pack_label = _esc(pack_label_raw)
        curve_label = _esc(str(meta.get("curve_label") or "Stars"))
        curve_unit = _esc(str(meta.get("curve_unit") or "stars"))
        curve_values = _get_curve_values(result)
        display_values = {day: _esc(_format_metric_value(curve_values.get(day))) for day in (1, 3, 7)}
        score_str, direction, stamp = _get_convergence_parts(result)
        convergence_escaped = _esc(_convergence_line(score_str, direction, stamp))
        demo = _is_demo(result)
        raw_hook = _get_hook(result)
        hook_lines = _wrap_text(raw_hook, max_chars=58, max_lines=2) if raw_hook else []
        hook_escaped_lines = [_esc(line) for line in hook_lines]

        parts = []
        parts.append('<svg width="1200" height="630" viewBox="0 0 1200 630" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Starfish by TAHRU share card">')
        parts.append('<rect width="1200" height="630" rx="24" fill="#0B1220"/>')
        parts.append('<rect x="0" y="0" width="1200" height="8" fill="#38BDF8"/>')

        parts.append('<text x="80" y="90" font-family="Arial, Helvetica, sans-serif" font-size="52" font-weight="700" fill="#F8FAFC">Will it go viral?</text>')

        pack_width = max(80, 44 + len(pack_label_raw) * 13)
        parts.append(f'<rect x="80" y="115" width="{pack_width}" height="38" rx="19" fill="#111827" stroke="#334155"/>')
        parts.append(f'<text x="99" y="141" font-family="Arial, Helvetica, sans-serif" font-size="20" fill="#38BDF8">{pack_label}</text>')

        if demo:
            parts.append('<text x="875" y="100" font-family="Arial, Helvetica, sans-serif" font-size="68" font-weight="900" fill="none" stroke="#F43F5E" stroke-width="2" opacity="0.9" transform="rotate(-8 950 80)">DEMO</text>')

        parts.append(f'<text x="80" y="198" font-family="Arial, Helvetica, sans-serif" font-size="22" font-weight="600" fill="#38BDF8">{curve_label} · {curve_unit}</text>')

        box_x = {1: 80, 3: 400, 7: 720}
        for day in (1, 3, 7):
            x = box_x[day]
            value = display_values[day]
            parts.append(f'<rect x="{x}" y="220" width="280" height="115" rx="12" fill="#0F172A" stroke="#1E293B"/>')
            parts.append(f'<text x="{x + 24}" y="257" font-family="Arial, Helvetica, sans-serif" font-size="18" fill="#64748B">Day {day}</text>')
            parts.append(f'<text x="{x + 24}" y="304" font-family="Arial, Helvetica, sans-serif" font-size="40" font-weight="700" fill="#F8FAFC">{value}</text>')
            parts.append(f'<text x="{x + 24}" y="327" font-family="Arial, Helvetica, sans-serif" font-size="16" fill="#64748B">{curve_unit}</text>')

        parts.append(f'<text x="80" y="370" font-family="Arial, Helvetica, sans-serif" font-size="24" fill="#F8FAFC">{convergence_escaped}</text>')

        numeric_vals = [v for v in curve_values.values() if v is not None and v == v]
        max_val = max(numeric_vals) if numeric_vals else 0
        if max_val <= 0:
            max_val = 1
        y_top = 405
        y_bottom = 455
        x_centers = {1: 220, 3: 540, 7: 860}
        coords = []
        for day in (1, 3, 7):
            x = x_centers[day]
            value = curve_values.get(day)
            if value is None:
                y = y_bottom
            else:
                y = y_bottom - (value / max_val) * (y_bottom - y_top)
            coords.append(f"{x},{y:.1f}")

        parts.append(f'<line x1="150" y1="{y_bottom}" x2="930" y2="{y_bottom}" stroke="#334155" stroke-width="2"/>')
        parts.append(f'<polyline points="{" ".join(coords)}" fill="none" stroke="#38BDF8" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>')

        for coord in coords:
            x, y = coord.split(",")
            parts.append(f'<circle cx="{x}" cy="{y}" r="7" fill="#38BDF8" stroke="#0B1220" stroke-width="2"/>')

        for day in (1, 3, 7):
            x = x_centers[day]
            parts.append(f'<text x="{x}" y="485" font-family="Arial, Helvetica, sans-serif" font-size="16" fill="#64748B" text-anchor="middle">Day {day}</text>')

        if hook_escaped_lines:
            y = 520
            for line in hook_escaped_lines:
                parts.append(f'<text x="80" y="{y}" font-family="Arial, Helvetica, sans-serif" font-size="24" fill="#E2E8F0">"{line}"</text>')
                y += 28
            note_y = y + 18
        else:
            note_y = 540

        parts.append(f'<text x="80" y="{note_y}" font-family="Arial, Helvetica, sans-serif" font-size="16" fill="#94A3B8">Simulation, not a promise.</text>')
        parts.append('<text x="80" y="605" font-family="Arial, Helvetica, sans-serif" font-size="20" font-weight="600" fill="#F8FAFC">Starfish by TAHRU</text>')
        parts.append('<text x="1120" y="605" font-family="Arial, Helvetica, sans-serif" font-size="16" fill="#94A3B8" text-anchor="end">W. T. McKnight, FRTSA, TAHRU</text>')
        parts.append('</svg>')
        return "".join(parts)
    except Exception:
        return _render_generic_svg(run_id)


def share_links(result, run_url):
    """Return prefilled sharing URLs and text for a run."""
    try:
        if not isinstance(result, dict):
            result = {}

        run_url = str(run_url or "")
        curve_values = _get_curve_values(result)
        day7 = _format_metric_value(curve_values.get(7))
        curve_label = str(_get_meta(result).get("curve_label") or "Stars")
        score_str, direction, _ = _get_convergence_parts(result)
        demo = _is_demo(result)
        hook = _get_hook(result)

        text = f"Will it go viral? Starfish simulated my launch: day 7 = {day7} {curve_label}"
        if demo:
            text += " (demo)"
        text += ", convergence "
        if score_str:
            text += score_str
            if direction:
                text += f" ({direction})"
        else:
            text += "pending"
        text += "."
        if hook:
            text += f' Hook: "{hook}"'
        text += " Simulation by Starfish by TAHRU."

        quoted_text = quote(text, safe="")
        quoted_url = quote(run_url, safe="")

        return {
            "copy_url": run_url,
            "x": f"https://twitter.com/intent/tweet?text={quoted_text}&url={quoted_url}",
            "linkedin": f"https://www.linkedin.com/sharing/share-offsite/?url={quoted_url}",
            "reddit": f"https://www.reddit.com/submit?url={quoted_url}&title={quoted_text}",
            "text": text,
        }
    except Exception:
        fallback_url = str(run_url or "")
        return {
            "copy_url": fallback_url,
            "x": f"https://twitter.com/intent/tweet?text={quote('Will it go viral? Simulation by Starfish by TAHRU.', safe='')}&url={quote(fallback_url, safe='')}",
            "linkedin": f"https://www.linkedin.com/sharing/share-offsite/?url={quote(fallback_url, safe='')}",
            "reddit": f"https://www.reddit.com/submit?url={quote(fallback_url, safe='')}&title={quote('Will it go viral? Simulation by Starfish by TAHRU.', safe='')}",
            "text": "Will it go viral? Simulation by Starfish by TAHRU.",
        }


def _safe_url(url):
    u = str(url or "").strip()
    if u.startswith(("https://", "http://", "/")):
        return u
    return "#"


def render_share_links_html(result, run_url):
    """Render a small HTML block with share links."""
    try:
        links = share_links(result, run_url)
        copy_url = html.escape(_safe_url(links.get("copy_url", "")), quote=True)
        x_href = html.escape(str(links.get("x", "")), quote=True)
        linkedin_href = html.escape(str(links.get("linkedin", "")), quote=True)
        reddit_href = html.escape(str(links.get("reddit", "")), quote=True)

        return (
            '<div class="share-links">'
            "<h3>Share this run</h3>"
            "<ul>"
            f'<li><a href="{copy_url}">Copy link</a></li>'
            f'<li><a href="{x_href}" target="_blank" rel="noopener">Share on X</a></li>'
            f'<li><a href="{linkedin_href}" target="_blank" rel="noopener">Share on LinkedIn</a></li>'
            f'<li><a href="{reddit_href}" target="_blank" rel="noopener">Share on Reddit</a></li>'
            "</ul>"
            '<p class="share-note">You click, you post. Nothing posts automatically.</p>'
            "</div>"
        )
    except Exception:
        return (
            '<div class="share-links">'
            "<h3>Share this run</h3>"
            '<p class="share-note">You click, you post. Nothing posts automatically.</p>'
            "</div>"
        )


def meta_tags(title, description, image_url="", page_url=""):
    """Return Open Graph and Twitter Card meta tags as an HTML string."""
    title = html.escape(str(title), quote=True)
    description = html.escape(str(description), quote=True)

    tags = [
        f'<meta property="og:title" content="{title}"/>',
        f'<meta property="og:description" content="{description}"/>',
        '<meta property="og:type" content="website"/>',
        '<meta name="twitter:card" content="summary_large_image"/>',
        f'<meta name="twitter:title" content="{title}"/>',
        f'<meta name="twitter:description" content="{description}"/>',
    ]

    if image_url:
        safe_image = html.escape(str(image_url), quote=True)
        tags.append(f'<meta property="og:image" content="{safe_image}"/>')
        tags.append(f'<meta name="twitter:image" content="{safe_image}"/>')

    if page_url:
        safe_page = html.escape(str(page_url), quote=True)
        tags.append(f'<meta property="og:url" content="{safe_page}"/>')

    return "\n".join(tags)