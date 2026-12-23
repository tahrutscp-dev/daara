"""Starfish by TAHRU run page (HTML, CSS, vanilla JS)."""

import html
import json
from datetime import datetime

from .config import DEFAULT_MODELS, PROVIDERS, VALID_AGENT_COUNTS
from .insights import build_insights
from .packs import list_packs
from .reach import REACH_CHANNELS
from .share_card import render_share_links_html

FAVICON_HREF = (
    "data:image/svg+xml;charset=utf-8,%3Csvg%20xmlns='http://www.w3.org/2000/svg'"
    "%20viewBox='0%200%20100%20100'%3E%3Cpolygon%20points='50,5%2061,35%2095,35"
    "%2067,55%2079,90%2050,68%2021,90%2033,55%205,35%2039,35'%20fill='%23005ea8'/%3E%3C/svg%3E"
)


# Job 057: the house-key token wording lives here so the run page and
# the run endpoint always say the same words.
def house_cost_line(agent_count: int) -> str:
    return f"This run uses {agent_count} of your tokens."


def insufficient_tokens_message(agent_count: int, balance: int) -> str:
    return (
        f"This run uses {agent_count} of your tokens, but your balance is "
        f"only {balance} tokens. Buy more tokens on the Buy page."
    )

# Job 027: the demo chooser and demo result pages share the hosted site's
# dark theme (same tokens as the landing and replay pages).
_DEMO_PAGE_STYLE = """
        :root {
            color-scheme: dark;
            --bg: #0b1220;
            --text: #e6edf3;
            --muted: #9aa8b8;
            --teal: #2dd4bf;
            --teal-strong: #5eead4;
            --card-surface: linear-gradient(180deg, rgba(255,255,255,0.05), rgba(255,255,255,0.025));
            --card-border: rgba(255,255,255,0.08);
            --hero-border: rgba(45,212,175,0.22);
        }
        * { box-sizing: border-box; }
        body { font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; color: var(--text); margin: 0; background: var(--bg); line-height: 1.6; }
        a { color: var(--teal); }
        a:hover { color: var(--teal-strong); }
        .site-header { position: sticky; top: 0; z-index: 10; background: rgba(11, 18, 32, 0.94); border-bottom: 1px solid var(--hero-border); backdrop-filter: blur(10px); }
        .header-inner { max-width: 1080px; margin: 0 auto; padding: 14px 24px; display: flex; align-items: center; justify-content: space-between; gap: 20px; flex-wrap: wrap; }
        .brand { display: inline-flex; align-items: center; gap: 10px; color: var(--text); font-weight: 700; font-size: 1.1rem; text-decoration: none; white-space: nowrap; }
        .brand:hover { color: var(--teal-strong); text-decoration: none; }
        .brand svg { display: block; }
        .site-nav { display: flex; gap: 1.25rem; flex-wrap: wrap; }
        .site-nav a { color: var(--muted); text-decoration: none; font-weight: 600; }
        .site-nav a:hover { color: var(--teal); text-decoration: none; }
        .site-nav a.active { color: var(--teal-strong); text-decoration: underline; text-underline-offset: 4px; }
        main { max-width: 1080px; margin: 0 auto; padding: 2.5rem 24px 3rem; }
        h1 { font-size: 2rem; margin: 0.5rem 0; letter-spacing: -0.02em; }
        h2 { letter-spacing: -0.01em; }
        .tagline { color: var(--muted); margin-top: 0; }
        .intro { color: var(--muted); max-width: 720px; }
        .demo-note, .demo-banner { background: rgba(45,212,175,0.08); border: 1px solid var(--hero-border); border-radius: 14px; padding: 0.75rem 1rem; color: var(--text); margin: 1rem 0; }
        .demo-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 1.25rem; margin: 1.5rem 0; }
        .demo-case-card { display: block; background: var(--card-surface); border: 1px solid var(--card-border); border-radius: 20px; padding: 0; overflow: hidden; text-decoration: none; color: var(--text); box-shadow: 0 10px 34px rgba(0,0,0,0.35); transition: border-color 0.2s, transform 0.2s; }
        .demo-case-img { display: block; width: 100%; aspect-ratio: 2 / 1; object-fit: cover; background: rgba(255,255,255,0.04); }
        .demo-case-body { padding: 1.25rem 1.5rem 1.5rem; }
        .demo-case-card:hover { border-color: var(--teal); transform: translateY(-3px); color: var(--text); text-decoration: none; }
        .demo-case-card h2 { margin: 0 0 0.5rem; font-size: 1.25rem; }
        .demo-case-card p { margin: 0.25rem 0; color: var(--muted); }
        .demo-case-card .meta { font-size: 0.9rem; }
        .demo-case-card .cta { display: inline-block; margin-top: 1rem; color: var(--teal); font-weight: 700; }
        .card { background: var(--card-surface); border: 1px solid var(--card-border); border-radius: 20px; padding: 2rem; margin: 1rem 0; box-shadow: 0 10px 34px rgba(0,0,0,0.35); }
        .card h2 { margin-top: 0; }
        table { border-collapse: collapse; width: 100%; margin: 0.75rem 0; background: rgba(255,255,255,0.02); }
        th, td { border: 1px solid var(--card-border); padding: 0.5rem 0.75rem; text-align: left; }
        th { background: rgba(45,212,175,0.12); color: var(--teal-strong); }
        blockquote { margin: 0.5rem 0; padding: 1rem 1.25rem; border-left: 4px solid var(--teal); background: rgba(45,212,175,0.08); border-radius: 0 12px 12px 0; color: var(--text); }
        .share-card { max-width: 100%; border: 1px solid var(--card-border); border-radius: 14px; }
        .verdict { font-size: 1.1rem; font-weight: 650; margin: 0 0 0.5rem; }
        .chart { width: 100%; height: auto; display: block; margin: 0.5rem 0 0; }
        .input-readme { white-space: pre-wrap; background: rgba(255,255,255,0.03); border: 1px solid var(--card-border); border-radius: 12px; padding: 1rem 1.25rem; margin: 0.5rem 0; }
        .input-meta { color: var(--muted); margin: 0.25rem 0; }
        .turn { border: 1px solid var(--card-border); border-radius: 14px; padding: 0.9rem 1.1rem; margin: 0.6rem 0; background: rgba(255,255,255,0.02); }
        .turn p { margin: 0.35rem 0 0; }
        .turn .turn-head { color: var(--muted); font-size: 0.88rem; font-weight: 650; }
        .chips { display: flex; flex-wrap: wrap; gap: 0.4rem; margin-top: 0.45rem; }
        .chip { border: 1px solid var(--hero-border); background: rgba(45,212,175,0.08); color: var(--teal-strong); border-radius: 999px; padding: 0.08rem 0.6rem; font-size: 0.8rem; font-weight: 600; }
        .pattern { margin: 0 0 1rem; }
        .pattern h3 { margin: 0 0 0.25rem; font-size: 1.02rem; }
        .pattern p { margin: 0; color: var(--text); }
        .day-notes { margin: 0.25rem 0 0; color: var(--muted); font-size: 0.92rem; }
        footer { max-width: 1080px; margin: 0 auto; padding: 1rem 24px 2rem; color: var(--muted); border-top: 1px solid var(--card-border); }
        @media (max-width: 700px) {
            .header-inner { padding: 12px 16px; }
            main { padding: 1.5rem 16px 2rem; }
            .card { padding: 1.25rem; border-radius: 16px; }
            footer { padding: 1rem 16px 2rem; }
        }
        @media (max-width: 1024px) {
            .demo-grid { grid-template-columns: repeat(2, 1fr); }
        }
        @media (max-width: 640px) {
            .demo-grid { grid-template-columns: 1fr; }
        }
"""


def _demo_header_html(active: str = "") -> str:
    """Sticky dark site header shared by the demo chooser and result pages.

    ``active`` names the nav item for the page being served ("run" when
    the chooser is served at /run); it marks only its own item.
    """
    items = [
        ("/", "Home", "home"),
        ("/run", "Run", "run"),
        ("/backtests", "Backtests", "backtests"),
        ("/dashboard", "Dashboard", "dashboard"),
        ("/history", "History", "history"),
        ("/account", "Account", "account"),
    ]
    links = []
    for href, label, key in items:
        if key == active:
            links.append(
                f'<a href="{href}" class="active" aria-current="page">{label}</a>'
            )
        else:
            links.append(f'<a href="{href}">{label}</a>')
    nav_links = "\n                ".join(links)
    return f"""<header class="site-header">
        <div class="header-inner">
            <a class="brand" href="/">
                <svg width="28" height="28" viewBox="0 0 40 40" aria-hidden="true" focusable="false"><polygon points="20,2 24,16 38,16 26,26 30,40 20,32 10,40 14,26 2,16 16,16" fill="#2dd4bf"></polygon></svg>
                <span>Daara by TAHRU</span>
            </a>
            <nav class="site-nav">
                {nav_links}
            </nav>
        </div>
    </header>"""


PACK_INPUT_DEFS = {
    "github": [
        {
            "name": "repo_url",
            "label": "Repository URL",
            "type": "text",
            "placeholder": "https://github.com/you/your-repo",
        },
        {
            "name": "readme",
            "label": "README text",
            "type": "textarea",
            "rows": 8,
            "placeholder": "Paste your README here. The agents read it the way a visitor would.",
        },
        {
            "name": "idea",
            "label": "The idea in one paragraph",
            "type": "textarea",
            "rows": 3,
            "placeholder": "One paragraph: what it is, who it is for, why now.",
        },
    ],
}


def register_pack_input_defs(slug, defs):
    """Register run-page field definitions for a pack (private side)."""
    PACK_INPUT_DEFS[slug] = list(defs)


def _resolve_field_defs(slug, registry_fields):
    """Return field definitions for a pack, preferring registry order if present."""
    default_defs = PACK_INPUT_DEFS.get(slug, [])
    if not registry_fields:
        return default_defs

    resolved = []
    for raw in registry_fields:
        if isinstance(raw, dict):
            name = raw.get("name") or raw.get("id") or raw.get("key")
        else:
            name = raw

        if not name:
            continue

        match = next((defn for defn in default_defs if defn.get("name") == name), None)
        if match is not None:
            resolved.append(match)
            continue

        textarea_names = {
            "description",
            "synopsis",
            "chapter_text",
            "pitch",
            "post_text",
            "readme",
            "idea",
            "media_description",
        }
        resolved.append(
            {
                "name": name,
                "label": name.replace("_", " ").title(),
                "type": "textarea" if name in textarea_names else "text",
                "placeholder": "",
            }
        )

    return resolved


def _agent_count_options_html() -> str:
    """Job 059: the run form's crowd sizes, generated from VALID_AGENT_COUNTS —
    the same constant the engine validates against — so the form can never
    offer a size the engine would refuse, or hide one it would accept."""
    return "\n".join(
        f'<option value="{count}"{" selected" if count == 100 else ""}>{count}</option>'
        for count in VALID_AGENT_COUNTS
    )


def render_run_page(demo_only: bool = False, signed_in: bool = False, house_balance: int | None = None) -> str:
    """Return the full HTML document for the Starfish run page."""
    packs = list_packs()

    selected_slug = "github"
    if packs and not any(pack.slug == "github" for pack in packs):
        selected_slug = packs[0].slug

    selected_display = "GitHub"

    pack_options_parts = []
    pack_display_names = {}
    for pack in packs:
        slug = pack.slug
        display_name = pack.display_name
        description = pack.description

        if slug == selected_slug:
            selected_display = display_name

        checked_attr = " checked" if slug == selected_slug else ""
        pack_display_names[slug] = display_name

        pack_options_parts.append(
            f'<label class="pack-card"><input type="radio" name="pack" value="{html.escape(slug)}"{checked_attr}>'
            f'<span class="pack-name">{html.escape(display_name)}'
            + (" <span class=\"pro-badge\">Pro</span>" if slug != "github" else "") + "</span>"
            + f'<span class="pack-desc">{html.escape(description)}</span>'
            f"</label>"
        )
    pack_options_html = "\n".join(pack_options_parts)

    pack_field_map = {}
    pack_inputs_parts = []
    for pack in packs:
        slug = pack.slug
        display_name = pack.display_name
        registry_fields = getattr(pack, "input_fields", None)
        field_defs = _resolve_field_defs(slug, registry_fields)
        field_map = []
        fields_html = []

        for field_def in field_defs:
            name = field_def["name"]
            field_id = field_def.get("id", name)
            label = field_def.get("label", name.replace("_", " ").title())
            field_type = field_def.get("type", "text")
            placeholder = field_def.get("placeholder", "")
            rows = field_def.get("rows", 3)

            escaped_field_id = html.escape(field_id)
            escaped_name = html.escape(name)
            escaped_label = html.escape(label)
            escaped_placeholder = html.escape(placeholder)

            example = placeholder[4:].strip() if placeholder.lower().startswith("e.g.") else placeholder
            if not example:
                example = f"Demo example for {label.lower()}"
            ro = " readonly" if demo_only else ""
            val = html.escape(example) if demo_only else ""
            if field_type == "textarea":
                fields_html.append(
                    f'<label class="field" for="{escaped_field_id}">'
                    f'<span class="field-label">{escaped_label}</span>'
                    f'<textarea id="{escaped_field_id}" name="{escaped_name}" rows="{rows}" placeholder="{escaped_placeholder}"{ro}>{val}</textarea>'
                    f"</label>"
                )
            else:
                fields_html.append(
                    f'<label class="field" for="{escaped_field_id}">'
                    f'<span class="field-label">{escaped_label}</span>'
                    f'<input type="text" id="{escaped_field_id}" name="{escaped_name}" placeholder="{escaped_placeholder}" value="{val}"{ro}>'
                    f"</label>"
                )

            field_map.append({"name": name, "id": field_id})

        pack_field_map[slug] = field_map

        hidden_attr = "" if slug == selected_slug else " hidden"
        hint = html.escape(
            f"Give the agents at least one input for the {display_name} pack. More signal, sharper prediction."
        )
        pack_inputs_parts.append(
            f'<div class="pack-inputs" id="inputs_{html.escape(slug)}"{hidden_attr}>'
            f'{"".join(fields_html)}'
            f'<p class="hint">{hint}</p>'
            f"</div>"
        )

    pack_inputs_html = "\n".join(pack_inputs_parts)

    provider_labels = {
        "deepseek": "DeepSeek",
        "openai": "OpenAI",
        "anthropic": "Anthropic",
        "openai-compatible": "OpenAI-compatible",
    }
    provider_options_parts = []
    for provider in PROVIDERS:
        selected_attr = " selected" if provider == "deepseek" else ""
        value = html.escape(provider)
        label = html.escape(provider_labels.get(provider, provider))
        provider_options_parts.append(f'<option value="{value}"{selected_attr}>{label}</option>')
    provider_options_html = "\n".join(provider_options_parts)

    agent_count_options_html = _agent_count_options_html()

    default_model_value = html.escape(DEFAULT_MODELS.get("deepseek", ""))
    model_defaults_json = json.dumps(DEFAULT_MODELS).replace("</", "<\\/")
    pack_display_names_json = json.dumps(pack_display_names).replace("</", "<\\/")
    pack_field_map_json = json.dumps(pack_field_map).replace("</", "<\\/")
    initial_inputs_heading = html.escape(f"{selected_display} inputs")

    # Job 050: the shared "Your current reach" section. Every field is
    # optional; blank means a cold launch, exactly as before.
    reach_ro = " readonly" if demo_only else ""
    reach_fields_html = []
    for channel_key, channel_label in REACH_CHANNELS:
        reach_fields_html.append(
            f'<label class="field" for="reach_{channel_key}">'
            f'<span class="field-label">{html.escape(channel_label)}</span>'
            f'<input type="number" min="0" step="1" class="reach-input" id="reach_{channel_key}" '
            f'name="reach_{channel_key}" placeholder="0"{reach_ro}>'
            f"</label>"
        )
    reach_section_html = (
        '<section class="card" aria-labelledby="reach-heading">'
        '<h2 id="reach-heading">Your current reach (optional)</h2>'
        '<p class="hint">The audience you already have, from your own accounts. '
        "Daara starts the prediction from that base and works outward. "
        "Counts are self-reported — never fetched, never checked. "
        "Leave every box blank for a cold launch.</p>"
        + "".join(reach_fields_html)
        + '<label class="field" for="reach_languages">'
        '<span class="field-label">Launch languages</span>'
        f'<input type="text" class="reach-input" id="reach_languages" name="reach_languages" '
        f'placeholder="English" value="English"{reach_ro}>'
        '<span class="hint">The languages the launch itself is in, comma-separated. '
        "A language opens the slice of your base that lives in it.</span>"
        "</label>"
        "</section>"
    )
    reach_channel_keys_json = json.dumps([key for key, _ in REACH_CHANNELS]).replace("</", "<\\/")

    # Job 057: the house-key offer block. Rendered only when the
    # caller passes a balance (house key configured, user signed in);
    # the page is otherwise exactly as before. The cost line follows
    # the chosen crowd size in the page script below.
    if house_balance is None:
        house_note_html = ""
        house_balance_json = "null"
    else:
        if house_balance < 100:
            initial_cost_line = insufficient_tokens_message(100, house_balance)
        else:
            initial_cost_line = house_cost_line(100)
        house_note_html = (
            '<div class="house-note" id="house_note">'
            f'<p id="house_cost_line">{html.escape(initial_cost_line)}</p>'
            f'<p class="note">Your balance: {house_balance:,} tokens. '
            "Runs on Daara's key cost 1 token per agent. "
            "Runs on your own key cost no tokens. "
            '<a href="/buy">Buy more tokens</a></p>'
            "</div>"
        )
        house_balance_json = str(house_balance)

    page = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Daara by TAHRU</title>
  <link rel="icon" href="__FAVICON_HREF__">
  <style>
    :root {
      color-scheme: dark;
      --bg: #0b1220;
      --text: #e6edf3;
      --muted: #9aa8b8;
      --teal: #2dd4bf;
      --teal-strong: #5eead4;
      --card-surface: linear-gradient(180deg, rgba(255,255,255,0.05), rgba(255,255,255,0.025));
      --card-border: rgba(255,255,255,0.08);
      --hero-border: rgba(45,212,175,0.22);
      --accent: #2dd4bf;
      --ink: var(--text);
      --surface: rgba(255,255,255,0.04);
      --border: rgba(255,255,255,0.1);
    }

    * {
      box-sizing: border-box;
    }

    html {
      background: var(--bg);
    }

    body {
      margin: 0;
      padding: 24px 16px 48px;
      color: var(--text);
      font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      line-height: 1.45;
      background: var(--bg);
    }

    [hidden] {
      display: none !important;
    }

    .page {
      max-width: 860px;
      margin: 0 auto;
    }

    header {
      display: flex;
      align-items: center;
      gap: 12px;
      margin: 12px 0 18px;
    }

    .brand-mark {
      width: 42px;
      height: 42px;
      flex: 0 0 42px;
    }

    h1 {
      margin: 0;
      font-size: 1.9rem;
      letter-spacing: -0.02em;
      line-height: 1.15;
    }

    .tagline {
      margin: 4px 0 0;
      color: var(--muted);
      font-size: 1.05rem;
    }

    h2 {
      margin: 0 0 12px;
      font-size: 1.25rem;
    }

    .card {
      background: var(--card-surface);
      border: 1px solid var(--card-border);
      border-radius: 14px;
      padding: 18px;
      margin: 18px 0;
    }

    .section-label {
      display: block;
      margin-bottom: 10px;
      font-weight: 700;
    }

    .pack-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
      gap: 10px;
    }

    .pack-card {
      position: relative;
      display: block;
      padding: 12px;
      background: rgba(255,255,255,0.04);
      border: 1px solid var(--border);
      border-radius: 12px;
      cursor: pointer;
      transition: border-color 0.15s ease, box-shadow 0.15s ease;
    }

    .pack-card input {
      position: absolute;
      opacity: 0;
      pointer-events: none;
    }

    .pack-card:has(input:checked) {
      border-color: var(--teal);
      box-shadow: 0 0 0 2px rgba(45, 212, 175, 0.16);
    }

    .pack-card:focus-within {
      outline: 2px solid rgba(45, 212, 175, 0.45);
      outline-offset: 1px;
    }

    .pack-card-disabled {
      opacity: 0.62;
      cursor: not-allowed;
      background: rgba(255,255,255,0.02);
    }

    .pack-name {
      display: block;
      font-weight: 700;
      margin-bottom: 4px;
    }

    .pack-desc {
      display: block;
      font-size: 0.86rem;
      color: var(--muted);
    }

    .coming-soon {
      display: inline-block;
      margin-left: 6px;
      padding: 2px 7px;
      border-radius: 999px;
      background: var(--muted);
      color: #0b1220;
      font-size: 0.78rem;
      vertical-align: middle;
    }

    .field {
      display: block;
      margin: 14px 0;
    }

    .field-label {
      display: block;
      margin-bottom: 6px;
      font-weight: 600;
    }

    input[type="text"],
    input[type="password"],
    textarea,
    select {
      width: 100%;
      padding: 10px;
      border: 1px solid var(--border);
      border-radius: 10px;
      background: rgba(255,255,255,0.06);
      color: var(--text);
      font-size: 1rem;
      font-family: inherit;
    }

    textarea {
      resize: vertical;
    }

    input:disabled,
    textarea:disabled,
    select:disabled {
      background: rgba(255,255,255,0.03);
      color: var(--muted);
      cursor: not-allowed;
      border-color: rgba(255,255,255,0.06);
    }

    .hint,
    .note {
      margin-top: 5px;
      color: var(--muted);
      font-size: 0.86rem;
    }

    .toggle-row {
      display: flex;
      align-items: flex-start;
      gap: 10px;
      margin: 16px 0;
      font-weight: 600;
    }

    .run-row {
      display: flex;
      align-items: center;
      gap: 12px;
      margin-top: 18px;
    }

    button.primary {
      border: none;
      border-radius: 999px;
      background: var(--teal);
      color: #0b1220;
      padding: 12px 24px;
      font-size: 1rem;
      font-weight: 700;
      cursor: pointer;
    }

    button.primary:disabled {
      opacity: 0.55;
      cursor: not-allowed;
    }

    .demo-badge {
      display: inline-block;
      margin-left: 10px;
      padding: 2px 9px;
      border-radius: 999px;
      background: var(--teal);
      color: #0b1220;
      font-size: 0.8rem;
    }

    .house-note {
      background: rgba(45,212,175,0.08);
      border: 1px solid var(--hero-border);
      border-radius: 14px;
      padding: 0.75rem 1rem;
      margin: 1rem 0;
    }

    .house-note p {
      margin: 0.25rem 0;
    }

    .spinner {
      display: inline-block;
      width: 20px;
      height: 20px;
      margin-right: 10px;
      border-radius: 50%;
      border: 3px solid var(--border);
      border-top-color: var(--teal);
      animation: spin 0.9s linear infinite;
      vertical-align: middle;
    }

    @keyframes spin {
      to {
        transform: rotate(360deg);
      }
    }

    #progress {
      display: flex;
      align-items: center;
      margin-top: 16px;
      color: var(--text);
    }

    .alert-error {
      border: 1px solid #f87171;
      background: rgba(176, 0, 32, 0.15);
      color: #fca5a5;
      border-radius: 10px;
      padding: 12px 14px;
      margin-top: 16px;
      font-weight: 600;
    }

    #result {
      border: 1px solid var(--card-border);
      border-radius: 16px;
      padding: 20px;
      margin-top: 18px;
      background: var(--card-surface);
    }

    .demo-stamp {
      background: rgba(240, 180, 41, 0.14);
      border: 1px solid rgba(240, 180, 41, 0.55);
      color: #f5c86b;
      padding: 10px 14px;
      border-radius: 10px;
      margin-bottom: 16px;
      font-weight: 600;
    }

    .chart {
      width: 100%;
      height: auto;
      background: rgba(255,255,255,0.02);
      border: 1px solid var(--card-border);
      border-radius: 14px;
      padding: 8px;
      margin-bottom: 16px;
    }

    .chart text {
      font-family: inherit;
    }

    .chart .chart-tick {
      fill: var(--muted);
      font-size: 11px;
    }

    .chart .axis-label {
      fill: var(--muted);
      font-size: 12px;
      font-weight: 600;
    }

    .chart .chart-point-label {
      fill: var(--text);
      font-size: 12px;
      font-weight: 700;
    }

    blockquote {
      margin: 10px 0;
      padding: 8px 14px;
      border-left: 3px solid var(--teal);
      background: var(--surface);
      border-radius: 0 10px 10px 0;
    }

    ol {
      padding-left: 20px;
    }

    .metadata {
      margin-top: 14px;
      color: var(--muted);
      font-size: 0.9rem;
    }

    textarea[readonly] {
      background: rgba(255,255,255,0.04);
      color: var(--text);
    }

    footer {
      margin-top: 32px;
      padding-top: 16px;
      border-top: 1px solid var(--border);
      color: var(--muted);
      font-size: 0.9rem;
    }

    .byline {
      font-weight: 600;
    }

    .site-nav {
      display: flex;
      flex-wrap: wrap;
      gap: 1rem;
      align-items: center;
      margin-top: 1rem;
    }

    .site-nav a {
      color: var(--teal);
      text-decoration: none;
      font-weight: 600;
      border-bottom: 1px solid transparent;
      padding-bottom: 0.125rem;
    }

    .site-nav a:hover {
      border-bottom-color: var(--teal);
    }

    .site-nav a.active {
      color: var(--teal-strong);
      border-bottom-color: var(--teal);
    }

    @media (max-width: 600px) {
      .site-nav {
        flex-direction: column;
        align-items: flex-start;
        gap: 0.75rem;
      }
    }
    </style>
</head>
<body>
  <div class="page">
    <header>
      <svg class="brand-mark" viewBox="0 0 100 100" aria-hidden="true">
        <polygon points="50,5 61,35 95,35 67,55 79,90 50,68 21,90 33,55 5,35 39,35" fill="#2dd4bf"></polygon>
      </svg>
      <div>
        <h1>Daara by TAHRU</h1>
        <p class="tagline">Predict whether something will go viral, before you publish it. Hundreds of AI agents play out the reaction over seven simulated days in minutes.</p>
        <nav class="site-nav" aria-label="Primary navigation">
          <a href="/">Home</a>
          <a href="/run" class="active" aria-current="page">Run</a>
          <a href="/backtests">Backtests</a>
        </nav>
      </div>
    </header>

    <main>
      <section class="card" aria-labelledby="pack-heading">
        <h2 id="pack-heading">Choose a scenario pack</h2>
        <div class="pack-grid" role="radiogroup" aria-label="Scenario pack">
__PACK_OPTIONS__
        </div>
      </section>

      <section class="card" aria-labelledby="inputs-heading">
        <h2 id="inputs-heading">__INITIAL_INPUTS_HEADING__</h2>
__PACK_INPUTS__
      </section>

__REACH_SECTION__

      <section class="card" aria-labelledby="simulation-heading">
        <h2 id="simulation-heading">Simulation settings</h2>

        <label class="field" for="agent_count">
          <span class="field-label">Agents</span>
          <select id="agent_count" name="agent_count">
__AGENT_COUNT_OPTIONS__
          </select>
          <span class="hint">More agents, steadier curve, higher provider cost.</span>
        </label>

        <label class="field" for="provider">
          <span class="field-label">Provider</span>
          <select id="provider" name="provider">
__PROVIDER_OPTIONS__
          </select>
        </label>

        <label class="field" for="model">
          <span class="field-label">Model</span>
          <input type="text" id="model" name="model" value="__DEFAULT_MODEL_VALUE__" autocomplete="off">
        </label>

        <div class="field" id="base_url_wrapper" hidden>
          <label for="base_url">
            <span class="field-label">Base URL</span>
          </label>
          <input type="text" id="base_url" name="base_url" placeholder="https://your-endpoint.example/v1" autocomplete="off">
        </div>

        <label class="field" for="api_key">
          <span class="field-label">Your provider API key</span>
          <input type="password" id="api_key" name="api_key" autocomplete="off">
          <span class="note">Your key, used for this run only, never stored.</span>
        </label>

        <label class="toggle-row">
          <input type="checkbox" id="demo" name="demo">
          <span>Demo mode — mock provider, no key needed. The result is stamped DEMO and is not a real prediction.</span>
        </label>

__HOUSE_NOTE__

        <div class="run-row">
          <button type="button" id="run_button" class="primary">Run simulation</button>
          <span id="demo_badge" class="demo-badge" hidden>DEMO</span>
        </div>

        <div id="progress" role="status" hidden>
          <span class="spinner" aria-hidden="true"></span>
          <span id="progress_status">Starting run…</span>
        </div>

        <div id="error" class="alert-error" role="alert" hidden></div>
      </section>

      <section id="result" hidden aria-labelledby="result-heading">
        <div id="demo_stamp" class="demo-stamp" hidden>DEMO — mock provider output, not a real prediction.</div>
        <div id="persist_warning" class="alert-error" role="alert" hidden>This run could not be saved. It will not appear in your history.</div>

        <h2 id="result-heading" tabindex="-1">Predicted curve — Stars</h2>
        <div id="chart" class="chart"></div>

        <h2>Top viral hook</h2>
        <p id="hook"></p>

        <h2>Top three changes</h2>
        <ol id="top_changes"></ol>

        <h2>The comment most likely to kill it</h2>
        <blockquote id="killer_comment"></blockquote>

        <p id="metadata" class="metadata"></p>

        <div id="result_inputs"></div>
        <div id="result_patterns"></div>
        <div id="result_voices"></div>

        <h2>Share summary</h2>
        <textarea id="share_summary" rows="5" readonly></textarea>
        <div class="run-row">
          <button type="button" id="copy_button" class="primary">Copy summary</button>
        </div>
        <div id="share_links" class="share-links"></div>
      </section>
    </main>

    <footer>
      <div class="byline">W. T. McKnight, FRTSA, TAHRU</div>
      <div>Open source runs on your own key. Daara covers zero AI costs on self-hosted runs.</div>
    </footer>
  </div>

  <script>
    (function () {
      "use strict";

      const ACCENT = "#2dd4bf";
      const MUTED = "#9aa8b8";
      const BORDER = "rgba(255,255,255,0.14)";

      const providerEl = document.getElementById('provider');
      const modelEl = document.getElementById('model');
      const baseUrlWrapper = document.getElementById('base_url_wrapper');
      const baseUrlEl = document.getElementById('base_url');
      const apiKeyEl = document.getElementById('api_key');
      const demoCheckbox = document.getElementById('demo');
      const demoBadge = document.getElementById('demo_badge');
      const runButton = document.getElementById('run_button');
      const progressEl = document.getElementById('progress');
      const progressStatus = document.getElementById('progress_status');
      const errorEl = document.getElementById('error');
      const resultEl = document.getElementById('result');
      const demoStamp = document.getElementById('demo_stamp');
      const hookEl = document.getElementById('hook');
      const topChangesEl = document.getElementById('top_changes');
      const killerCommentEl = document.getElementById('killer_comment');
      const metadataEl = document.getElementById('metadata');
      const chartEl = document.getElementById('chart');
      const shareSummaryEl = document.getElementById('share_summary');
      const copyButton = document.getElementById('copy_button');
      const resultHeadingEl = document.getElementById('result-heading');
      const resultInputsEl = document.getElementById('result_inputs');
      const resultPatternsEl = document.getElementById('result_patterns');
      const resultVoicesEl = document.getElementById('result_voices');

      const MODEL_DEFAULTS = __MODEL_DEFAULTS_JSON__;
      const PACK_DISPLAY_NAMES = __PACK_DISPLAY_NAMES_JSON__;
      const PACK_FIELD_MAP = __PACK_FIELD_MAP_JSON__;
      const REACH_CHANNEL_KEYS = __REACH_CHANNEL_KEYS_JSON__;
      const HOUSE_BALANCE = __HOUSE_BALANCE_JSON__;
      const houseNoteEl = document.getElementById('house_note');
      const houseCostLineEl = document.getElementById('house_cost_line');
      const agentCountEl = document.getElementById('agent_count');

      const packRadios = Array.from(document.querySelectorAll('input[name="pack"]'));
      const packInputFields = Array.from(document.querySelectorAll('.pack-inputs input, .pack-inputs textarea, .pack-inputs select'));
      const packInputSections = Array.from(document.querySelectorAll('.pack-inputs'));
      const packRadioInitialDisabled = new Map(packRadios.map((el) => [el, el.disabled]));

      let runSnapshot = null;
      let pollTimer = null;
      let pollStarted = 0;
      let consecutivePollErrors = 0;
      const POLL_INTERVAL_MS = 1500;
      const POLL_TIMEOUT_MS = 600000;
      const MAX_POLL_ERRORS = 3;

      function showError(message) {
        errorEl.textContent = message;
        errorEl.hidden = false;
      }

      function hideError() {
        errorEl.textContent = "";
        errorEl.hidden = true;
      }

      function setProgress(message) {
        progressStatus.textContent = message || "";
        progressEl.hidden = false;
      }

      function getSelectedPack() {
        const selected = document.querySelector('input[name="pack"]:checked');
        return selected ? selected.value : "github";
      }

      function updatePackInputs() {
        const pack = getSelectedPack();
        const display = PACK_DISPLAY_NAMES[pack] || pack;
        document.getElementById('inputs-heading').textContent = display + " inputs";
        packInputSections.forEach((section) => {
          section.hidden = section.id !== ("inputs_" + pack);
        });
      }

      function syncProvider() {
        const provider = providerEl.value;
        modelEl.value = MODEL_DEFAULTS[provider] || "";
        baseUrlWrapper.hidden = provider !== "openai-compatible";
      }

      function syncDemoFields() {
        const demo = demoCheckbox.checked;
        providerEl.disabled = demo;
        modelEl.disabled = demo;
        baseUrlEl.disabled = demo;
        apiKeyEl.disabled = demo;
        demoBadge.hidden = !demo;
      }

      function setRunControlsDisabled(disabled) {
        packRadios.forEach((radio) => {
          radio.disabled = disabled;
        });
        packInputFields.forEach((field) => {
          field.disabled = disabled;
        });
        document.getElementById('agent_count').disabled = disabled;
        document.querySelectorAll('.reach-input').forEach((el) => {
          el.disabled = disabled;
        });
        providerEl.disabled = disabled;
        modelEl.disabled = disabled;
        baseUrlEl.disabled = disabled;
        apiKeyEl.disabled = disabled;
        demoCheckbox.disabled = disabled;

        if (!disabled) {
          packRadios.forEach((radio) => {
            radio.disabled = packRadioInitialDisabled.get(radio);
          });
          syncDemoFields();
        }
      }

      providerEl.addEventListener('change', syncProvider);
      demoCheckbox.addEventListener('change', syncDemoFields);

      // Job 057: the house-key offer line. It shows only while the
      // run would go on Daara's key (no key typed, demo off), and its
      // cost line follows the chosen crowd size.
      function syncHouseNote() {
        if (!houseNoteEl || !houseCostLineEl) return;
        const usesHouse = !demoCheckbox.checked && !apiKeyEl.value.trim();
        houseNoteEl.hidden = !usesHouse;
        if (!usesHouse) return;
        const size = parseInt(agentCountEl.value, 10);
        if (HOUSE_BALANCE !== null && HOUSE_BALANCE < size) {
          houseCostLineEl.textContent = "This run uses " + size + " of your tokens, but your balance is only " + HOUSE_BALANCE + " tokens. Buy more tokens on the Buy page.";
        } else {
          houseCostLineEl.textContent = "This run uses " + size + " of your tokens.";
        }
      }
      agentCountEl.addEventListener('change', syncHouseNote);
      apiKeyEl.addEventListener('input', syncHouseNote);
      demoCheckbox.addEventListener('change', syncHouseNote);
      syncHouseNote();

      const demoQuery = new URLSearchParams(window.location.search);
      if (demoQuery.get('demo') === '1') {
        demoCheckbox.checked = true;
        if (typeof syncDemoFields === 'function') {
          syncDemoFields();
        }
      }
      packRadios.forEach((radio) => radio.addEventListener('change', updatePackInputs));

      providerEl.dispatchEvent(new Event('change'));
      syncDemoFields();
      updatePackInputs();

      function getCurvePoints(curve) {
        if (!Array.isArray(curve)) return [];
        const out = [];
        for (const item of curve) {
          let day = null;
          let stars = null;
          if (Array.isArray(item)) {
            day = Number(item[0]);
            stars = Number(item[1]);
          } else if (item && typeof item === 'object') {
            day = Number(item.day !== undefined ? item.day : item[0]);
            stars = Number(
              item.value !== undefined && item.value !== null
                ? item.value
                : (item.stars !== undefined && item.stars !== null ? item.stars : item[1])
            );
          }
          if (Number.isFinite(day) && Number.isFinite(stars)) {
            out.push([day, stars]);
          }
        }
        return out;
      }

      function smoothPath(points) {
        if (!points.length) return "";
        let d = "M " + points[0].x + " " + points[0].y;
        for (let i = 0; i < points.length - 1; i++) {
          const p0 = i > 0 ? points[i - 1] : points[i];
          const p1 = points[i];
          const p2 = points[i + 1];
          const p3 = i + 2 < points.length ? points[i + 2] : p2;
          const cp1x = p1.x + (p2.x - p0.x) / 6;
          const cp1y = p1.y + (p2.y - p0.y) / 6;
          const cp2x = p2.x - (p3.x - p1.x) / 6;
          const cp2y = p2.y - (p3.y - p1.y) / 6;
          d += " C " + cp1x + " " + cp1y + ", " + cp2x + " " + cp2y + ", " + p2.x + " " + p2.y;
        }
        return d;
      }

      function formatChartNumber(value) {
        return Number(value.toFixed(2)).toString();
      }

      function buildChartSVG(points, curveLabel) {
        const W = 640;
        const H = 320;
        const padL = 50;
        const padR = 16;
        const padT = 18;
        const padB = 46;
        const innerW = W - padL - padR;
        const innerH = H - padT - padB;

        const maxStars = points.length ? points.reduce((max, p) => Math.max(max, p[1]), 0) : 0;
        const yMax = maxStars > 0 ? Math.max(1, Math.ceil(maxStars * 1.08)) : 1;
        const xMin = 1;
        const xMax = 7;
        const label = curveLabel || "Stars";

        const xFor = (day) => padL + ((day - xMin) / (xMax - xMin)) * innerW;
        const yFor = (stars) => padT + innerH - (stars / yMax) * innerH;
        const chartPoints = points.map((p) => ({
          x: xFor(p[0]),
          y: yFor(p[1]),
          day: p[0],
          stars: p[1]
        }));

        const parts = [];
        parts.push('<svg viewBox="0 0 640 320" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Predicted curve chart">');
        parts.push('<rect x="' + padL + '" y="' + padT + '" width="' + innerW + '" height="' + innerH + '" fill="rgba(255,255,255,0.02)" stroke="' + BORDER + '" />');

        for (let i = 0; i <= 5; i++) {
          const value = (yMax / 5) * i;
          const y = yFor(value);
          parts.push('<line x1="' + padL + '" y1="' + y + '" x2="' + (W - padR) + '" y2="' + y + '" stroke="' + BORDER + '" stroke-width="1" />');
          parts.push('<text x="' + (padL - 8) + '" y="' + (y + 4) + '" text-anchor="end" class="chart-tick">' + formatChartNumber(value) + '</text>');
        }

        [1, 3, 7].forEach((day) => {
          const x = xFor(day);
          parts.push('<line x1="' + x + '" y1="' + (padT + innerH) + '" x2="' + x + '" y2="' + (padT + innerH + 5) + '" stroke="' + MUTED + '" />');
          parts.push('<text x="' + x + '" y="' + (padT + innerH + 20) + '" text-anchor="middle" class="chart-tick">' + day + '</text>');
        });

        parts.push('<text x="' + (padL - 30) + '" y="' + (padT + innerH / 2) + '" text-anchor="middle" transform="rotate(-90 ' + (padL - 30) + ' ' + (padT + innerH / 2) + ')" class="axis-label">' + label + '</text>');
        parts.push('<text x="' + (padL + innerW / 2) + '" y="' + (H - 12) + '" text-anchor="middle" class="axis-label">Day</text>');

        if (chartPoints.length > 0) {
          if (chartPoints.length > 1) {
            parts.push('<path d="' + smoothPath(chartPoints) + '" fill="none" stroke="' + ACCENT + '" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" />');
          }
          chartPoints.forEach((p) => {
            parts.push('<circle cx="' + p.x + '" cy="' + p.y + '" r="5" fill="' + ACCENT + '" />');
            parts.push('<text x="' + p.x + '" y="' + (p.y - 9) + '" text-anchor="middle" class="chart-point-label">' + p.stars + '</text>');
          });
        }

        parts.push('</svg>');
        return parts.join('');
      }

      function renderInputsBox() {
        resultInputsEl.textContent = "";
        if (!runSnapshot || !runSnapshot.inputs) return;
        const entries = Object.entries(runSnapshot.inputs).filter((pair) => pair[1]);
        if (!entries.length) return;
        const heading = document.createElement('h2');
        heading.textContent = "What went in";
        resultInputsEl.appendChild(heading);
        entries.forEach((pair) => {
          const p = document.createElement('p');
          const strong = document.createElement('strong');
          strong.textContent = pair[0].replace(/_/g, " ") + ": ";
          p.appendChild(strong);
          const value = String(pair[1]);
          p.appendChild(document.createTextNode(value.length > 600 ? value.slice(0, 600) + "…" : value));
          resultInputsEl.appendChild(p);
        });
      }

      function renderInsightsBox(result, runId) {
        resultPatternsEl.textContent = "";
        resultVoicesEl.textContent = "";
        const insights = result.insights || {};
        const patterns = Array.isArray(insights.patterns) ? insights.patterns : [];
        const daySummaries = Array.isArray(insights.day_summaries) ? insights.day_summaries : [];
        if (patterns.length || daySummaries.length) {
          const heading = document.createElement('h2');
          heading.textContent = "How the crowd moved";
          resultPatternsEl.appendChild(heading);
          patterns.forEach((pattern) => {
            const div = document.createElement('div');
            const h3 = document.createElement('h3');
            h3.textContent = pattern.title || "";
            const p = document.createElement('p');
            p.textContent = pattern.text || "";
            div.appendChild(h3);
            div.appendChild(p);
            resultPatternsEl.appendChild(div);
          });
          daySummaries.forEach((summary) => {
            const p = document.createElement('p');
            const sentiment = summary.sentiment === null || summary.sentiment === undefined
              ? "—"
              : (summary.sentiment >= 0 ? "+" : "") + Number(summary.sentiment).toFixed(2);
            p.textContent = "Day " + summary.day + ": reached " + summary.exposed
              + ", spread " + ((summary.primary || 0) + (summary.secondary || 0))
              + ", comments " + summary.comments + ", sentiment " + sentiment + ".";
            resultPatternsEl.appendChild(p);
          });
        }
        const highlights = insights.highlights || {};
        const shares = Array.isArray(highlights.shares) ? highlights.shares : [];
        const pushback = Array.isArray(highlights.pushback) ? highlights.pushback : [];
        if (shares.length || pushback.length) {
          const heading = document.createElement('h2');
          heading.textContent = "Voices from the crowd";
          resultVoicesEl.appendChild(heading);
          const addTurns = (title, turns) => {
            if (!turns.length) return;
            const h3 = document.createElement('h3');
            h3.textContent = title;
            resultVoicesEl.appendChild(h3);
            turns.forEach((turn) => {
              const p = document.createElement('p');
              const bits = ["Day " + turn.day, turn.archetype, turn.platform].filter(Boolean).join(" · ");
              const cardBits = [turn.layer, turn.sector, turn.skepticism].filter(Boolean).join(" · ");
              p.textContent = (bits ? bits + " — " : "") + (turn.text || "") + (cardBits ? " (" + cardBits + ")" : "");
              resultVoicesEl.appendChild(p);
            });
          };
          addTurns("The loudest shares", shares);
          addTurns("The strongest pushback", pushback);
          if (runId) {
            const p = document.createElement('p');
            const a = document.createElement('a');
            a.href = "/runs/" + encodeURIComponent(runId) + "/replay";
            a.textContent = "Read the full replay — every agent, every day";
            p.appendChild(a);
            resultVoicesEl.appendChild(p);
          }
        }
      }

      function renderResult(result, demo, runId) {
        const resultDemo = demo === true;
        demoStamp.hidden = !resultDemo;
        document.getElementById('persist_warning').hidden = !(result && result.persist_failed);
        hookEl.textContent = result.hook || "";
        killerCommentEl.textContent = result.killer_comment || "";

        topChangesEl.textContent = "";
        const topChanges = Array.isArray(result.top_changes) ? result.top_changes : [];
        topChanges.forEach((change) => {
          const li = document.createElement('li');
          li.textContent = change;
          topChangesEl.appendChild(li);
        });

        const metadata = result.metadata || {};
        const curveLabel = metadata.curve_label || "Stars";
        const curvePoints = getCurvePoints(result.curve);
        chartEl.innerHTML = buildChartSVG(curvePoints, curveLabel);
        resultHeadingEl.textContent = "Predicted curve — " + curveLabel;

        const usage = result.usage || {};
        const totalTokens = usage.total_tokens !== undefined && usage.total_tokens !== null
          ? usage.total_tokens
          : (usage.prompt_tokens || 0) + (usage.completion_tokens || 0);
        let costValue = metadata.estimated_cost_usd;
        if (costValue === undefined || costValue === null) costValue = result.estimated_cost;
        if (costValue === undefined || costValue === null) costValue = result.cost;
        if (costValue === undefined || costValue === null) costValue = usage.cost;
        if (resultDemo && (costValue === undefined || costValue === null)) costValue = 0;
        const costText = costValue === null || costValue === undefined
          ? "cost unknown"
          : "$" + Number(costValue).toFixed(4);

        const providerName = metadata.provider || (runSnapshot && runSnapshot.provider) || providerEl.value;
        const modelName = metadata.model || (runSnapshot && runSnapshot.model) || modelEl.value;
        const agents = result.agent_count !== undefined && result.agent_count !== null
          ? result.agent_count
          : (runSnapshot ? runSnapshot.agent_count : null);
        const packSlug = result.pack_slug || (runSnapshot && runSnapshot.pack) || "github";
        const packDisplay = PACK_DISPLAY_NAMES[packSlug] || packSlug;
        const seed = result.seed !== undefined && result.seed !== null ? result.seed : "";

        metadataEl.textContent = packDisplay + " · " + agents + " agents · " + providerName + " · " + modelName + " · " + totalTokens.toLocaleString() + " tokens · " + costText + " · seed " + seed;

        renderInputsBox();
        renderInsightsBox(result, runId);

        const curveLines = curvePoints.map((point) => "Day " + point[0] + ": " + point[1] + " " + curveLabel.toLowerCase()).join("\\n");
        const topChangesLines = topChanges.map((change, index) => (index + 1) + ". " + change).join("\\n");
        const killerLine = result.killer_comment ? "Killer comment: " + result.killer_comment : "";
        shareSummaryEl.value = (result.hook || "") + "\\n" + curveLines + "\\n\\nTop three changes:\\n" + topChangesLines + "\\n\\n" + killerLine + "\\n\\nPredicted with Daara by TAHRU" + (resultDemo ? " (DEMO)" : "");

        const shareEl = document.getElementById('share_links');
        if (shareEl && runId) {
          const replayUrl = window.location.origin + "/runs/" + encodeURIComponent(runId) + "/replay";
          const shareText = "Will it go viral? " + (result.hook || "") + " Simulation by Daara by TAHRU" + (resultDemo ? " (demo)" : "");
          shareEl.innerHTML = "<h2>Share this run</h2>"
            + '<p><a href="' + replayUrl + '">Copy link: replay page</a> · '
            + '<a target="_blank" rel="noopener" href="https://twitter.com/intent/tweet?text=' + encodeURIComponent(shareText) + "&url=" + encodeURIComponent(replayUrl) + '">Share on X</a> · '
            + '<a target="_blank" rel="noopener" href="https://www.linkedin.com/sharing/share-offsite/?url=' + encodeURIComponent(replayUrl) + '">Share on LinkedIn</a> · '
            + '<a target="_blank" rel="noopener" href="https://www.reddit.com/submit?url=' + encodeURIComponent(replayUrl) + "&title=" + encodeURIComponent(shareText) + '">Share on Reddit</a> · '
            + '<a href="/runs/' + encodeURIComponent(runId) + '/card.svg">Share card</a></p>'
            + "<p>You click, you post. Nothing posts automatically.</p>";
        }

        resultEl.hidden = false;
        resultHeadingEl.focus();
      }

      function finishRun() {
        if (pollTimer) clearTimeout(pollTimer);
        progressEl.hidden = true;
        runButton.disabled = false;
        setRunControlsDisabled(false);
      }

      function schedulePoll(runId) {
        if (pollTimer) clearTimeout(pollTimer);
        pollTimer = setTimeout(() => poll(runId), POLL_INTERVAL_MS);
      }

      async function poll(runId) {
        if (Date.now() - pollStarted > POLL_TIMEOUT_MS) {
          showError("Timed out after 10 minutes waiting for the simulation. Try fewer agents or demo mode.");
          finishRun();
          return;
        }

        try {
          const response = await fetch("/api/runs/" + encodeURIComponent(runId));
          if (!response.ok) {
            let detail = null;
            try {
              const errData = await response.json();
              detail = errData.detail || errData.message || errData.error;
            } catch (_) {
              // ignore non-JSON error bodies
            }
            throw new Error(detail || "Server returned " + response.status + " while checking the run.");
          }

          const data = await response.json().catch(() => ({}));
          consecutivePollErrors = 0;
          const status = data.status;

          if (status === "queued" || status === "running") {
            const agentText = runSnapshot ? runSnapshot.agent_count : document.getElementById('agent_count').value;
            setProgress("Simulating seven days with " + agentText + " agents…");
            schedulePoll(runId);
            return;
          }

          if (status === "done") {
            renderResult(data.result || data, data.demo, runId);
            finishRun();
            return;
          }

          if (status === "failed") {
            const detail = data.error || data.detail || data.message || "Simulation failed.";
            showError(detail);
            finishRun();
            return;
          }

          const agentText = runSnapshot ? runSnapshot.agent_count : document.getElementById('agent_count').value;
          setProgress("Simulating seven days with " + agentText + " agents…");
          schedulePoll(runId);
        } catch (err) {
          consecutivePollErrors += 1;
          if (consecutivePollErrors >= MAX_POLL_ERRORS) {
            showError("Lost contact with the server while polling: " + (err.message || err));
            finishRun();
            return;
          }
          setProgress("Network hiccup; retrying…");
          schedulePoll(runId);
        }
      }

      async function runSimulation() {
        const pack = getSelectedPack();
        const fields = PACK_FIELD_MAP[pack] || [];
        const inputs = {};
        let nonEmptyInputs = 0;
        fields.forEach((field) => {
          const el = document.getElementById(field.id);
          const value = el ? el.value.trim() : "";
          inputs[field.name] = value;
          if (value) nonEmptyInputs += 1;
        });

        // Job 050: current reach rides along when any of it is
        // entered. Blank everywhere sends nothing, and the run is a
        // cold launch exactly as before.
        const reachChannels = [];
        REACH_CHANNEL_KEYS.forEach((channel) => {
          const el = document.getElementById('reach_' + channel);
          const raw = el ? el.value.trim() : "";
          if (raw) {
            const count = parseInt(raw, 10);
            reachChannels.push({ channel: channel, count: isNaN(count) ? raw : count });
          }
        });
        if (reachChannels.length) {
          inputs.reach_channels = reachChannels;
        }
        const languagesEl = document.getElementById('reach_languages');
        const languagesRaw = languagesEl ? languagesEl.value.trim() : "";
        if (languagesRaw) {
          const languages = languagesRaw.split(',').map((s) => s.trim()).filter(Boolean);
          if (languages.length) {
            inputs.launch_languages = languages;
          }
        }

        const agentCount = parseInt(document.getElementById('agent_count').value, 10);
        const provider = providerEl.value;
        const model = modelEl.value.trim();
        const baseUrl = baseUrlEl.value.trim();
        const apiKey = apiKeyEl.value.trim();
        const demo = demoCheckbox.checked;

        hideError();
        resultEl.hidden = true;

        if (nonEmptyInputs === 0) {
          showError("Give the agents at least one input for the " + (PACK_DISPLAY_NAMES[pack] || pack) + " pack.");
          return;
        }

        if (!demo && !apiKey && !houseNoteEl) {
          showError("Add your provider API key, or switch to demo mode.");
          return;
        }

        if (!demo && provider === "openai-compatible" && !baseUrl) {
          showError("OpenAI-compatible providers need a base URL.");
          return;
        }

        runSnapshot = {
          pack: pack,
          agent_count: agentCount,
          provider: provider,
          model: model,
          demo: demo,
          inputs: inputs
        };
        runButton.disabled = true;
        setRunControlsDisabled(true);
        setProgress("Starting run…");
        hideError();
        resultEl.hidden = true;

        const body = {
          pack: pack,
          inputs: inputs,
          agent_count: agentCount,
          provider: provider,
          model: model,
          base_url: baseUrl,
          api_key: apiKey,
          demo: demo
        };

        try {
          const response = await fetch("/api/runs", {
            method: "POST",
            headers: {
              "Content-Type": "application/json"
            },
            body: JSON.stringify(body)
          });

          if (!response.ok) {
            let detail = null;
            try {
              const errData = await response.json();
              detail = errData.detail || errData.message || errData.error;
            } catch (_) {
              // ignore non-JSON error bodies
            }
            throw new Error(detail || "Server returned " + response.status + " for the run request.");
          }

          const created = await response.json().catch(() => ({}));
          const runId = created.id || created.run_id || created.job_id;
          apiKeyEl.value = "";

          if (!runId) {
            throw new Error("Run accepted but no run id was returned. Please try again.");
          }

          pollStarted = Date.now();
          consecutivePollErrors = 0;
          poll(runId);
        } catch (err) {
          showError(err.message || "Could not start the run.");
          finishRun();
        }
      }

      runButton.addEventListener('click', runSimulation);

      copyButton.addEventListener('click', async () => {
        const text = shareSummaryEl.value;
        if (!text) return;

        let copied = false;

        try {
          await navigator.clipboard.writeText(text);
          copied = true;
        } catch (_) {
          try {
            shareSummaryEl.removeAttribute('readonly');
            shareSummaryEl.select();
            copied = document.execCommand('copy');
            shareSummaryEl.setAttribute('readonly', 'readonly');
            if (document.activeElement && document.activeElement.select) {
              document.activeElement.select();
            }
          } catch (_) {
            copied = false;
          }
        }

        copyButton.textContent = copied ? "Copied" : "Select and copy";
        setTimeout(() => {
          copyButton.textContent = "Copy summary";
        }, 1500);
      });
    })();
  </script>
</body>
</html>"""

    page = (
        page
        .replace("__FAVICON_HREF__", FAVICON_HREF)
        .replace("__PACK_OPTIONS__", pack_options_html)
        .replace("__PROVIDER_OPTIONS__", provider_options_html)
        .replace("__AGENT_COUNT_OPTIONS__", agent_count_options_html)
        .replace("__MODEL_DEFAULTS_JSON__", model_defaults_json)
        .replace("__DEFAULT_MODEL_VALUE__", default_model_value)
        .replace("__INITIAL_INPUTS_HEADING__", initial_inputs_heading)
        .replace("__PACK_INPUTS__", pack_inputs_html)
        .replace("__REACH_SECTION__", reach_section_html)
        .replace("__HOUSE_NOTE__", house_note_html)
        .replace("__HOUSE_BALANCE_JSON__", house_balance_json)
        .replace("__REACH_CHANNEL_KEYS_JSON__", reach_channel_keys_json)
        .replace("__PACK_DISPLAY_NAMES_JSON__", pack_display_names_json)
        .replace("__PACK_FIELD_MAP_JSON__", pack_field_map_json)
    )
    if demo_only:
        page = page.replace(
            '<input type="checkbox" id="demo" name="demo">',
            '<input type="checkbox" id="demo" name="demo" checked disabled>')
        page = page.replace('<select id="agent_count" name="agent_count">',
                            '<select id="agent_count" name="agent_count" disabled>')
        page = page.replace('<select id="provider" name="provider">',
                            '<select id="provider" name="provider" disabled>')
        page = page.replace('id="model" name="model"', 'id="model" name="model" readonly')
        page = page.replace('id="api_key" name="api_key"', 'id="api_key" name="api_key" disabled')
        page = page.replace(
            '<h2 id="pack-heading">Choose a scenario pack</h2>',
            '<h2 id="pack-heading">Choose a scenario pack</h2>'
            '<p class="demo-only-note"><strong>Demo only.</strong> The fields are '
            'filled in with our example and locked — just click Run. '
            '<a href="/login">Sign in</a> for real runs with your own AI key.</p>')
        page = page.replace('>Run simulation</button>', '>Run demo</button>')
    if signed_in:
        # Job 041: the app nav — Home and Backtests belong to the
        # public site only.
        page = page.replace('          <a href="/">Home</a>\n', '')
        page = page.replace('          <a href="/backtests">Backtests</a>\n', '')
    return page




# The Starfish demo case points at the private repo, which has no
# public social image; its card shows the public repo's image instead.
_DEMO_IMAGE_REPO_OVERRIDES = {
    "tahrutscp-dev/starfish": "tahrutscp-dev/daara",
}


def render_demo_chooser_page(cases: list, active: str = "") -> str:
    cards = []
    for case in cases:
        slug = html.escape(case.get("slug", ""), quote=True)
        name = html.escape(case.get("name", ""), quote=True)
        blurb = html.escape(case.get("blurb", ""), quote=True)
        launch_year = html.escape(str(case.get("launch_year", "")), quote=True)
        repo = html.escape(case.get("repo", ""), quote=True)
        image_repo = _DEMO_IMAGE_REPO_OVERRIDES.get(
            str(case.get("repo", "")), str(case.get("repo", ""))
        )
        image_url = html.escape(
            f"https://opengraph.githubassets.com/1/{image_repo}", quote=True
        )
        cards.append(
            f"""
            <a class="demo-case-card" href="/demo/{slug}">
                <img class="demo-case-img" src="{image_url}" alt="" loading="lazy" onerror="this.remove()">
                <div class="demo-case-body">
                <h2>{name}</h2>
                <p>{blurb}</p>
                <p class="meta">Launched {launch_year} · {repo}</p>
                <span class="cta">Run this demo</span>
                </div>
            </a>
            """
        )

    return f"""<!doctype html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Try the demo — Daara by TAHRU</title>
    <link rel="icon" href="{FAVICON_HREF}">
    <style>{_DEMO_PAGE_STYLE}</style>
</head>
<body>
    {_demo_header_html(active)}
    <main>
        <h1>Daara by TAHRU</h1>
        <p class="tagline">Predict whether something will go viral, before you publish it.</p>
        <h2>Try the demo — pick a launch</h2>
        <p class="intro">Pick one of these launches. You get the full run: what went in, what the crowd did with it over seven simulated days, and the backtest against what actually happened.</p>
        <p class="demo-note">Every demo here is a real Daara run, recorded on the live model with the outcome hidden while it ran. No key, no sign-up.</p>
        <div class="demo-grid">
            {''.join(cards)}
        </div>
    </main>
    <footer>W. T. McKnight, FRTSA, TAHRU</footer>
</body>
</html>"""


def _esc(value) -> str:
    return html.escape(str(value), quote=True)


def _curve_chart_svg(curve: list, curve_label: str) -> str:
    """Render the day 1/3/7 curve as an SVG chart (Job 026 landing style)."""
    by_day: dict[int, float] = {}
    for point in curve or []:
        if not isinstance(point, dict):
            continue
        try:
            day = int(point.get("day"))
            value = float(point.get("value"))
        except (TypeError, ValueError):
            continue
        by_day[day] = value

    days = [day for day in (1, 3, 7) if day in by_day]
    if not days:
        return ""

    label = _esc(curve_label or "Stars")
    max_value = max(by_day[day] for day in days)
    xs = {1: 40, 3: 140, 7: 250}

    def y_for(value: float) -> float:
        if max_value <= 0:
            return 150.0
        return 150.0 - (value / max_value) * 118.0

    points = [(xs[day], y_for(by_day[day]), day, by_day[day]) for day in days]
    polyline = " ".join(f"{x:.0f},{y:.0f}" for x, y, _, _ in points)
    area = ""
    circles = ""
    labels = ""
    for x, y, day, value in points:
        display = f"{value:,.0f}" if float(value).is_integer() else f"{value:,.1f}"
        circles += f'<circle cx="{x:.0f}" cy="{y:.0f}" r="5" fill="#2dd4bf"/>'
        labels += (
            f'<text x="{x:.0f}" y="{max(y - 12, 14):.0f}" text-anchor="middle" '
            f'fill="#e6edf3" font-size="14" font-weight="700">{_esc(display)}</text>'
            f'<text x="{x:.0f}" y="168" text-anchor="middle" fill="#9aa8b8" '
            f'font-size="12">Day {day}</text>'
        )
    if len(points) > 1:
        area = (
            f'<path d="M{points[0][0]:.0f} {points[0][1]:.0f} '
            + " ".join(f"L{x:.0f} {y:.0f}" for x, y, _, _ in points[1:])
            + f' L{points[-1][0]:.0f} 150 L{points[0][0]:.0f} 150 Z" fill="url(#curveFill)"/>'
        )
    aria = ", ".join(
        f"{by_day[day]:,.0f} on day {day}" for day in days
    )
    return f"""
        <svg class="chart" viewBox="0 0 320 180" role="img" aria-label="{label} in the first seven days: {_esc(aria)}">
          <defs>
            <linearGradient id="curveFill" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stop-color="#2dd4bf" stop-opacity="0.25"/>
              <stop offset="100%" stop-color="#2dd4bf" stop-opacity="0"/>
            </linearGradient>
          </defs>
          <line x1="30" y1="150" x2="290" y2="150" stroke="rgba(255,255,255,0.18)" stroke-width="1"/>
          <line x1="30" y1="30" x2="30" y2="150" stroke="rgba(255,255,255,0.18)" stroke-width="1"/>
          {area}
          <polyline points="{polyline}" fill="none" stroke="#2dd4bf" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
          {circles}
          {labels}
        </svg>"""


def _turn_html(turn: dict) -> str:
    day = _esc(turn.get("day", ""))
    archetype = _esc(turn.get("archetype", "") or "Agent")
    action = _esc(turn.get("action", ""))
    text = _esc(turn.get("text", ""))
    chips = []
    for label, key in (
        ("Layer", "layer"),
        ("Sector", "sector"),
        ("Skepticism", "skepticism"),
        ("Platform", "platform"),
    ):
        value = turn.get(key)
        if isinstance(value, str) and value.strip():
            chips.append(f'<span class="chip">{label}: {_esc(value)}</span>')
    chips_html = f'<div class="chips">{"".join(chips)}</div>' if chips else ""
    return f"""
            <div class="turn">
                <span class="turn-head">Day {day} · {archetype} · {action}</span>
                <p>{text}</p>
                {chips_html}
            </div>"""


def _input_section_html(case: dict) -> str:
    name = _esc(case.get("name", ""))
    repo = _esc(case.get("repo", ""))
    pack = _esc(case.get("pack", ""))
    launch_date = _esc(case.get("launch_date", ""))
    blurb = _esc(case.get("blurb", ""))
    inputs = case.get("inputs") if isinstance(case.get("inputs"), dict) else {}

    meta_bits = []
    if repo:
        meta_bits.append(f"Repository: {repo}")
    if pack:
        meta_bits.append(f"Pack: {pack}")
    if launch_date:
        meta_bits.append(f"Launched: {launch_date}")
    meta_html = ""
    if meta_bits:
        meta_html = f'<p class="input-meta">{" · ".join(meta_bits)}</p>'

    repo_url = inputs.get("repo_url")
    repo_line = ""
    if isinstance(repo_url, str) and repo_url.strip():
        safe_url = _esc(repo_url)
        repo_line = f'<p class="input-meta">Repository URL: <a href="{safe_url}">{safe_url}</a></p>'

    idea = inputs.get("idea")
    idea_html = ""
    if isinstance(idea, str) and idea.strip():
        idea_html = f"<h3>The pitch the agents reacted to</h3><p>{_esc(idea)}</p>"

    readme = inputs.get("readme")
    readme_html = ""
    if isinstance(readme, str) and readme.strip():
        readme_html = (
            "<h3>The README the agents read</h3>"
            f'<div class="input-readme">{_esc(readme)}</div>'
        )

    extra_html = ""
    for key, value in inputs.items():
        if key in {"repo_url", "idea", "readme"}:
            continue
        if isinstance(value, str) and value.strip():
            label = _esc(key.replace("_", " ").title())
            extra_html += f"<h3>{label}</h3><p>{_esc(value)}</p>"

    blurb_html = f"<p>{blurb}</p>" if blurb else ""
    return f"""
        <section class="card" id="demo-input">
            <h2>What went in — {name}</h2>
            {blurb_html}
            {meta_html}
            {repo_line}
            {idea_html}
            {readme_html}
            {extra_html}
        </section>"""


def _thoughts_section_html(insights: dict, run_id: str) -> str:
    day_summaries = insights.get("day_summaries") or []
    highlights = insights.get("highlights") or {}
    shares = highlights.get("shares") or []
    pushback = highlights.get("pushback") or []
    if not day_summaries and not shares and not pushback:
        return ""

    rows = []
    notes = []
    for summary in day_summaries:
        spread = int(summary.get("primary") or 0) + int(summary.get("secondary") or 0)
        sentiment = summary.get("sentiment")
        sentiment_text = "—" if sentiment is None else f"{float(sentiment):+.2f}"
        rows.append(
            f"<tr><td>Day {_esc(summary.get('day', ''))}</td>"
            f"<td>{_esc(summary.get('exposed', ''))}</td>"
            f"<td>{spread}</td>"
            f"<td>{_esc(summary.get('comments', ''))}</td>"
            f"<td>{sentiment_text}</td></tr>"
        )
        for note in summary.get("notable_comments") or []:
            notes.append(
                f'<p class="day-notes">Day {_esc(summary.get("day", ""))}: “{_esc(note)}”</p>'
            )

    table_html = ""
    if rows:
        table_html = f"""
            <h3>Day by day</h3>
            <table>
                <thead><tr><th>Day</th><th>Reached</th><th>Shares</th><th>Comments</th><th>Sentiment</th></tr></thead>
                <tbody>{''.join(rows)}</tbody>
            </table>
            {''.join(notes)}"""

    shares_html = ""
    if shares:
        shares_html = "<h3>The loudest shares</h3>" + "".join(
            _turn_html(turn) for turn in shares
        )
    pushback_html = ""
    if pushback:
        pushback_html = "<h3>The strongest pushback</h3>" + "".join(
            _turn_html(turn) for turn in pushback
        )

    replay_html = ""
    if run_id:
        safe_run_id = _esc(run_id)
        replay_html = (
            f'<p><a href="/runs/{safe_run_id}/replay">Read the full replay — '
            "every agent, every day</a></p>"
        )

    return f"""
        <section class="card" id="demo-thoughts">
            <h2>What the crowd did</h2>
            {table_html}
            {shares_html}
            {pushback_html}
            {replay_html}
        </section>"""


def _patterns_section_html(insights: dict) -> str:
    patterns = insights.get("patterns") or []
    if not patterns:
        return ""
    items = []
    for pattern in patterns:
        title = _esc(pattern.get("title", ""))
        text = _esc(pattern.get("text", ""))
        if title or text:
            items.append(
                f'<div class="pattern"><h3>{title}</h3><p>{text}</p></div>'
            )
    if not items:
        return ""
    return f"""
        <section class="card" id="demo-patterns">
            <h2>How the crowd moved</h2>
            {''.join(items)}
        </section>"""


def _what_actually_happened_html(result: dict, case: dict | None) -> str:
    """Job 055: the recorded demo pages state the launch's real outcome
    under the predicted curve — the actual total with its as-of date,
    and the direction outcome — joined by slug from
    backtests/results.json at render time. Read-only: a slug with no
    backtest case, or a missing/unreadable results file, renders
    nothing. Every number comes from the recorded case; none is
    invented here.
    """
    slug = ""
    if case:
        slug = str(case.get("slug") or "")
    if not slug and isinstance(result, dict):
        slug = str(result.get("demo_case") or "")
    if not slug:
        return ""

    from .backtests import DEMO_CASE_DISPLAY, load_local_results

    results = load_local_results()
    if not results:
        return ""
    match = None
    for entry in results.get("cases") or []:
        if isinstance(entry, dict) and entry.get("slug") == slug:
            match = entry
            break
    if match is None:
        return ""

    stars_total = match.get("stars_total")
    if not isinstance(stars_total, int) or isinstance(stars_total, bool):
        return ""
    name = DEMO_CASE_DISPLAY.get(slug, (str(match.get("repo") or slug), ""))[0]

    as_of_raw = str(match.get("outcome_as_of") or "")
    try:
        parsed = datetime.strptime(as_of_raw, "%Y-%m-%d")
        as_of_text = f"{parsed.strftime('%B')} {parsed.day}, {parsed.year}"
    except ValueError:
        as_of_text = as_of_raw

    direction_sentence = ""
    predicted = str(match.get("predicted_direction") or "")
    actual = str(match.get("actual_direction") or "")
    if predicted and actual:
        direction_sentence = (
            f" Daara called the direction {_esc(predicted)}; "
            f"the launch went {_esc(actual)}."
        )

    return f"""
        <section class="card" id="what-actually-happened">
            <h2>What actually happened</h2>
            <p>{_esc(name)} stands at {stars_total:,} stars as of {_esc(as_of_text)}.{direction_sentence}</p>
        </section>"""


def render_demo_result_page(result: dict | None, comparison: dict | None, run_id: str = "", case: dict | None = None) -> str:
    if not result:
        return f"""<!doctype html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Demo result not found — Daara by TAHRU</title>
    <link rel="icon" href="{FAVICON_HREF}">
    <style>{_DEMO_PAGE_STYLE}</style>
</head>
<body>
    {_demo_header_html()}
    <main>
        <h1>Daara by TAHRU</h1>
        <p class="tagline">Predict whether something will go viral, before you publish it.</p>
        <h2>Demo result not found</h2>
        <p>The run may have expired.</p>
        <p><a href="/run">Back to the demo chooser</a></p>
    </main>
    <footer>W. T. McKnight, FRTSA, TAHRU</footer>
</body>
</html>"""

    comparison_name = ""
    if comparison:
        comparison_name = html.escape(comparison.get("name", ""), quote=True)
    case_name = ""
    if case:
        case_name = html.escape(str(case.get("name", "")), quote=True)
    heading_name = comparison_name or case_name or "Your launch"

    curve = result.get("curve", [])
    curve_by_day = {}
    for point in curve:
        try:
            day = int(point.get("day"))
            value = point.get("value")
            curve_by_day[day] = value
        except (TypeError, ValueError):
            continue

    def curve_value(day: int) -> str:
        value = curve_by_day.get(day)
        if value is None:
            return "—"
        return html.escape(str(value), quote=True)

    metadata = result.get("metadata") if isinstance(result.get("metadata"), dict) else {}
    curve_label = str(metadata.get("curve_label") or "Stars")
    chart_svg = _curve_chart_svg(curve, curve_label)

    insights = result.get("insights") if isinstance(result.get("insights"), dict) else {}
    # Job 055: insights are derived from the result's own transcript, so
    # rebuild them at render time when the transcript is present —
    # recorded demos carry the wording from the day they were recorded,
    # and the pages must speak in the current language without
    # re-recording. A result with no usable transcript keeps the
    # insights it arrived with.
    fresh_insights = build_insights(result)
    if fresh_insights.get("verdict"):
        insights = fresh_insights
    verdict = str(insights.get("verdict") or "")
    verdict_html = ""
    if verdict:
        verdict_html = f'<p class="verdict">{html.escape(verdict, quote=True)}</p>'

    input_section = _input_section_html(case) if case else ""
    outcome_section = _what_actually_happened_html(result, case)
    thoughts_section = _thoughts_section_html(insights, run_id)
    patterns_section = _patterns_section_html(insights)

    hook = html.escape(str(result.get("hook", "")), quote=True)
    killer_comment = html.escape(str(result.get("killer_comment", "")), quote=True)

    top_changes = result.get("top_changes", []) or []
    top_changes_items = []
    for change in top_changes:
        top_changes_items.append(f"<li>{html.escape(str(change), quote=True)}</li>")

    share_section = ""
    if run_id:
        safe_run_id = html.escape(run_id, quote=True)
        share_links = render_share_links_html(result, f"/demo/result/{safe_run_id}")
        share_section = f"""
        <section class="card">
            <h2>Share card</h2>
            <img class="share-card" src="/runs/{safe_run_id}/card.svg" alt="Share card">
            {share_links}
        </section>"""

    comparison_section = ""
    if comparison is not None:
        if comparison.get("pending"):
            source_note = html.escape(str(comparison.get("source_note", "")), quote=True)
            comparison_section = f"""
            <section class="card" id="backtest-comparison">
                <h2>Backtest — predicted vs what actually happened</h2>
                <p>This is Daara predicting its own launch. The prediction is published before launch and scored in public on day 1, 3 and 7. Outcome pending.</p>
                <p>{source_note}</p>
                <p><a href="/backtests">See all backtests</a></p>
            </section>"""
        else:
            predicted_direction = html.escape(str(comparison.get("predicted_direction", "")), quote=True)
            actual_direction = html.escape(str(comparison.get("actual_direction", "")), quote=True)
            outcome_as_of = html.escape(str(comparison.get("outcome_as_of", "")), quote=True)
            stars_total = comparison.get("stars_total")
            stars_total_display = "—" if stars_total is None else html.escape(str(stars_total), quote=True)

            predicted_curve = comparison.get("predicted_curve", []) or []
            predicted_day7 = None
            for point in predicted_curve:
                try:
                    if int(point.get("day")) == 7:
                        predicted_day7 = point.get("value")
                        break
                except (TypeError, ValueError):
                    continue
            predicted_day7_display = "—" if predicted_day7 is None else html.escape(str(predicted_day7), quote=True)

            direction_match = bool(comparison.get("direction_match"))
            if direction_match:
                verdict = "Direction match — Daara called the direction right."
            else:
                verdict = "Direction miss — Daara called the direction wrong."

            curve_errors = comparison.get("curve_errors", []) or []
            error_rows = []
            for error in curve_errors:
                day = html.escape(str(error.get("day", "")), quote=True)
                predicted = error.get("predicted")
                actual = error.get("actual")
                pct_error = error.get("pct_error")
                predicted_display = "—" if predicted is None else html.escape(str(predicted), quote=True)
                actual_display = "—" if actual is None else html.escape(str(actual), quote=True)
                pct_display = "—" if pct_error is None else html.escape(str(pct_error), quote=True)
                error_rows.append(
                    f"<tr><td>{day}</td><td>{predicted_display}</td><td>{actual_display}</td><td>{pct_display}</td></tr>"
                )

            error_table = ""
            if error_rows:
                error_table = f"""
                <h3>Per-day predicted vs actual</h3>
                <table>
                    <thead><tr><th>Day</th><th>Predicted</th><th>Actual</th><th>Pct error</th></tr></thead>
                    <tbody>{''.join(error_rows)}</tbody>
                </table>"""

            source_note = html.escape(str(comparison.get("source_note", "")), quote=True)
            hook_note_raw = comparison.get("hook_note", "")
            hook_note = ""
            if hook_note_raw:
                hook_note = f"<p>{html.escape(str(hook_note_raw), quote=True)}</p>"

            comparison_section = f"""
            <section class="card" id="backtest-comparison">
                <h2>Backtest — predicted vs what actually happened</h2>
                <table>
                    <thead><tr><th>Metric</th><th>Predicted</th><th>Actual</th></tr></thead>
                    <tbody>
                        <tr><td>Direction</td><td>{predicted_direction}</td><td>{actual_direction}</td></tr>
                        <tr><td>Total stars</td><td>{predicted_day7_display}</td><td>{stars_total_display} as of {outcome_as_of}</td></tr>
                    </tbody>
                </table>
                <p>{html.escape(verdict, quote=True)}</p>
                {error_table}
                <p>{source_note}</p>
                {hook_note}
                <p><a href="/backtests">See all backtests</a></p>
            </section>"""

    persist_note = ""
    if result.get("persist_failed"):
        persist_note = (
            '<p class="demo-banner">This run could not be saved. '
            "It will not appear in your history.</p>"
        )

    note_banner = ""
    result_note = str(result.get("note") or "").strip()
    if result_note:
        note_banner = (
            f'<p class="demo-banner">{html.escape(result_note, quote=True)}</p>'
        )

    closing_links = '<p><a href="/run">Run another demo</a>'
    if run_id:
        safe_run_id = html.escape(run_id, quote=True)
        closing_links += f' · <a href="/runs/{safe_run_id}/replay">Watch the replay</a>'
    closing_links += "</p>"

    return f"""<!doctype html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Demo result — {heading_name} — Daara by TAHRU</title>
    <link rel="icon" href="{FAVICON_HREF}">
    <style>{_DEMO_PAGE_STYLE}</style>
</head>
<body>
    {_demo_header_html()}
    <main>
        <h1>Daara by TAHRU</h1>
        <p class="tagline">Predict whether something will go viral, before you publish it.</p>
        {note_banner}
        {persist_note}
        <h2>Demo result — {heading_name}</h2>
        {input_section}
        <section class="card">
            <h2>Predicted curve</h2>
            {verdict_html}
            {chart_svg}
            <table>
                <thead><tr><th>Day</th><th>Value</th></tr></thead>
                <tbody>
                    <tr><td>Day 1</td><td>{curve_value(1)}</td></tr>
                    <tr><td>Day 3</td><td>{curve_value(3)}</td></tr>
                    <tr><td>Day 7</td><td>{curve_value(7)}</td></tr>
                </tbody>
            </table>
        </section>
        {outcome_section}
        {thoughts_section}
        {patterns_section}
        <section class="card">
            <h2>Top viral hook</h2>
            <p>{hook}</p>
        </section>
        <section class="card">
            <h2>Top three changes</h2>
            <ol>
                {''.join(top_changes_items)}
            </ol>
        </section>
        <section class="card">
            <h2>The comment most likely to kill it</h2>
            <blockquote>{killer_comment}</blockquote>
        </section>
        {share_section}
        {comparison_section}
        {closing_links}
    </main>
    <footer>W. T. McKnight, FRTSA, TAHRU</footer>
</body>
</html>"""


# Closed packs register their run-page fields with this module (see
# closed_packs.register_all). When THIS module is imported first, that
# registration runs while page is still loading: closed_packs' import of
# register_pack_input_defs fails, packs.py swallows the ImportError, and
# every closed pack's fields silently never register — the run form loses
# the social, launches, stories and business fields. Complete the
# registration here, now that the module is whole. In the public tree
# closed_packs does not exist and this is a no-op.
try:
    from . import closed_packs as _closed_packs
except ImportError:
    _closed_packs = None
if _closed_packs is not None:
    _closed_packs.register_page_fields()
