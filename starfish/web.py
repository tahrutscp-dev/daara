"""Slim public FastAPI app for Starfish by TAHRU.

This module is copied into the public tree and intentionally contains no
secrets, closed pack definitions, or acquisition code. It exposes a small
JSON API and HTML pages for running simulations with the open-source
engine + GitHub pack.
"""

from __future__ import annotations

import os
import threading
import uuid
from collections import OrderedDict
from typing import Any, Dict

from fastapi import Body, FastAPI, HTTPException, Request
from fastapi.encoders import jsonable_encoder
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response

from .backtests import (
    build_demo_comparison,
    demo_case_by_slug,
    demo_seed_for_slug,
    load_demo_cases,
    load_results_for_page,
)
from .insights import build_insights
from .backtests_page import render_backtests_page
from .config import (
    DEFAULT_BASE_URLS,
    DEFAULT_MODELS,
    PROVIDERS,
    VALID_AGENT_COUNTS,
    StarfishConfig,
)
from .engine import run_simulation
from .packs import get_pack, list_packs
from .page import (
    render_demo_chooser_page,
    render_demo_result_page,
    render_run_page,
)
from .prediction_page import render_prediction_page
from .providers import MockChatClient
from .replay_page import render_replay_page
from .share_card import render_share_card_svg
from .urls import prefix_html, root_path
from .urls import url as app_url

app = FastAPI(title="Starfish by TAHRU", version="public", root_path=root_path())


@app.middleware("http")
async def _prefix_html_middleware(request: Request, call_next):
    """Prefix internal links in HTML when hosted under a path prefix."""
    response = await call_next(request)
    if not root_path() or "text/html" not in response.headers.get("content-type", ""):
        return response
    body = b"".join([chunk async for chunk in response.body_iterator])
    headers = dict(response.headers)
    headers.pop("content-length", None)
    return Response(content=prefix_html(body.decode("utf-8", "replace")),
                    status_code=response.status_code, headers=headers,
                    media_type="text/html")


runs: "OrderedDict[str, Dict[str, Any]]" = OrderedDict()
runs_lock = threading.Lock()
MAX_RUNS = 100


def _get_field(obj: Any, name: str, default: Any = None) -> Any:
    """Read a field from a SimulationResult object or dict."""
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def _to_float(value: Any) -> float | None:
    """Return value as a float, or None when that is not possible."""
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _stars_for_value(value: Any, denominator: float) -> str:
    """Return a five-star string for a curve value."""
    numeric_value = _to_float(value)
    if numeric_value is None or denominator <= 0 or numeric_value <= 0:
        return "☆☆☆☆☆"

    ratio = min(max(numeric_value / denominator, 0.0), 1.0)
    filled = max(1, min(5, int(round(ratio * 5))))
    return "★" * filled + "☆" * (5 - filled)


def _serialize_result(result: Any, demo: bool) -> Dict[str, Any]:
    """Serialize a SimulationResult to the public JSON shape.

    The public shape intentionally excludes internal/code secret fields and
    normalizes the curve into a list of JSON-friendly objects.
    """
    metadata = _get_field(result, "metadata", {}) or {}
    if not isinstance(metadata, dict):
        metadata = {}

    curve = _get_field(result, "curve", ()) or ()

    max_curve_value = 0.0
    for point in curve:
        if isinstance(point, (tuple, list)) and len(point) >= 2:
            numeric_value = _to_float(point[1])
            if numeric_value is not None:
                max_curve_value = max(max_curve_value, numeric_value)

    reachable_audience = _to_float(metadata.get("reachable_audience"))
    denominator = (
        reachable_audience
        if reachable_audience is not None and reachable_audience > 0
        else max_curve_value
    )

    curve_points = []
    for point in curve:
        if not isinstance(point, (tuple, list)) or len(point) < 2:
            continue
        day, value = point[0], point[1]
        curve_points.append(
            {
                "day": day,
                "value": value,
                "stars": _stars_for_value(value, denominator),
            }
        )

    usage = _get_field(result, "usage", {}) or {}
    if not isinstance(usage, dict):
        usage = {}

    top_changes = _get_field(result, "top_changes", ()) or ()
    if isinstance(top_changes, (tuple, list)):
        top_changes_out = list(top_changes)
    else:
        top_changes_out = []

    transcript = _get_field(result, "transcript", None) or metadata.get("transcript")

    metadata_out = {
        "provider": metadata.get("provider"),
        "model": metadata.get("model"),
        "reachable_audience": metadata.get("reachable_audience"),
        "days": metadata.get("days", 7),
        "curve_unit": metadata.get("curve_unit", ""),
        "curve_label": metadata.get("curve_label", ""),
        "spread_actions": metadata.get("spread_actions", []),
        "convergence_score": metadata.get("convergence_score"),
        "convergence_direction": metadata.get("convergence_direction"),
        "convergence_source": metadata.get("convergence_source"),
        "convergence_stamp": metadata.get("convergence_stamp"),
        "agent_layers": metadata.get("agent_layers", []),
        "transcript": transcript,
    }

    return {
        "pack": _get_field(result, "pack_slug") or _get_field(result, "pack"),
        "agent_count": _get_field(result, "agent_count"),
        "status": "done",
        "curve": curve_points,
        "hook": _get_field(result, "hook"),
        "top_changes": top_changes_out,
        "killer_comment": _get_field(result, "killer_comment"),
        "usage": {
            "calls": usage.get("calls", 0),
            "prompt_tokens": usage.get("prompt_tokens", 0),
            "completion_tokens": usage.get("completion_tokens", 0),
            "total_tokens": usage.get("total_tokens", 0),
        },
        "seed": _get_field(result, "seed"),
        "demo": demo,
        "metadata": metadata_out,
    }


def _pack_to_dict(pack: Any) -> Dict[str, Any]:
    """Normalize a pack definition object or dict to a public JSON shape."""
    if isinstance(pack, dict):
        return {
            "slug": pack.get("slug") or pack.get("display_name") or "",
            "display_name": pack.get("display_name") or pack.get("slug") or "",
            "description": pack.get("description") or "",
            "input_fields": pack.get("input_fields") or [],
            "curve_unit": pack.get("curve_unit") or "",
            "curve_label": pack.get("curve_label") or "",
        }

    return {
        "slug": getattr(pack, "slug", None) or getattr(pack, "display_name", "") or "",
        "display_name": getattr(pack, "display_name", None) or getattr(pack, "slug", "") or "",
        "description": getattr(pack, "description", "") or "",
        "input_fields": getattr(pack, "input_fields", []) or [],
        "curve_unit": getattr(pack, "curve_unit", "") or "",
        "curve_label": getattr(pack, "curve_label", "") or "",
    }


def _public_pack_list() -> list[Dict[str, Any]]:
    """Return public-safe pack summaries for the API."""
    return [_pack_to_dict(p) for p in list_packs()]


def _scrub_text(text: str, secrets: list[str]) -> str:
    """Remove API keys and placeholder secrets from an error or log string."""
    for secret in secrets:
        if secret:
            text = text.replace(secret, "[redacted]")
    return text


def _execute_run(run_id: str, run_payload: Dict[str, Any]) -> None:
    """Run a simulation in a background thread and store the result.

    The API key is kept only in the local `run_payload` for this thread and is
    nulled after the run, even if the run fails. It is never stored in the
    in-memory run registry and never logged.
    """
    try:
        config = StarfishConfig(
            provider=run_payload["provider"],
            api_key=run_payload["api_key"],
            agent_count=run_payload["agent_count"],
            base_url=run_payload["base_url"],
            model=run_payload["model"] or "",
        )

        result = run_simulation(
            pack_slug=run_payload["pack"],
            inputs=run_payload["inputs"],
            agent_count=run_payload["agent_count"],
            config=config,
            client=MockChatClient() if run_payload["demo"] else None,
            seed=run_payload["seed"],
        )

        serialized = _serialize_result(result, run_payload["demo"])

        # The SimulationResult should already contain these fields, but the
        # run payload is the authoritative fallback for registry consistency.
        serialized["pack"] = serialized.get("pack") or run_payload["pack"]
        serialized["agent_count"] = (
            serialized.get("agent_count")
            if serialized.get("agent_count") is not None
            else run_payload["agent_count"]
        )
        serialized["seed"] = (
            serialized.get("seed")
            if serialized.get("seed") is not None
            else run_payload["seed"]
        )

        metadata = serialized.setdefault("metadata", {})
        if isinstance(metadata, dict):
            metadata["provider"] = metadata.get("provider") or run_payload["provider"]
            metadata["model"] = metadata.get("model") or run_payload["model"]

        demo_slug = run_payload.get("demo_case")
        if demo_slug:
            serialized["demo_case"] = demo_slug
            card = demo_case_by_slug(demo_slug)
            if card is not None:
                try:
                    serialized["metadata"]["backtest"] = build_demo_comparison(
                        card["case"], result)
                except Exception:
                    pass

        try:
            serialized["insights"] = build_insights(serialized)
        except Exception:
            serialized["insights"] = {}

        with runs_lock:
            runs[run_id] = {"run_id": run_id, **serialized}

    except Exception as exc:  # noqa: BLE001
        error = _scrub_text(str(exc), [run_payload.get("api_key"), "demo-placeholder"])
        with runs_lock:
            runs[run_id] = {"run_id": run_id, "status": "failed", "error": error}
    finally:
        run_payload["api_key"] = None


@app.get("/healthz")
@app.get("/api/healthz")
def healthz() -> JSONResponse:
    return JSONResponse({"status": "ok"})


@app.get("/api/packs")
def api_packs() -> JSONResponse:
    return JSONResponse(jsonable_encoder(_public_pack_list()))


@app.get("/", response_class=HTMLResponse)
@app.get("/run", response_class=HTMLResponse)
def run_page(request: Request) -> HTMLResponse:
    if request.query_params.get("demo") == "1":
        return HTMLResponse(render_demo_chooser_page(load_demo_cases()))
    return HTMLResponse(render_run_page())


@app.get("/demo", response_class=HTMLResponse)
def demo_chooser_page() -> HTMLResponse:
    return HTMLResponse(render_demo_chooser_page(load_demo_cases()))


@app.get("/demo/result/{run_id}", response_class=HTMLResponse)
def demo_result_page(run_id: str) -> HTMLResponse:
    with runs_lock:
        entry = runs.get(run_id)

    result = entry if entry and entry.get("status") == "done" else None
    comparison = None
    case = None
    if result:
        metadata = result.get("metadata")
        if isinstance(metadata, dict):
            comparison = metadata.get("backtest")
        slug = result.get("demo_case")
        if isinstance(slug, str) and slug:
            case = demo_case_by_slug(slug)
    return HTMLResponse(render_demo_result_page(result, comparison, run_id=run_id, case=case))


@app.get("/demo/{slug}")
def demo_case_run(slug: str) -> RedirectResponse:
    card = demo_case_by_slug(slug)
    if card is None:
        raise HTTPException(status_code=404, detail="demo case not found")

    run_id = uuid.uuid4().hex
    run_payload: Dict[str, Any] = {
        "pack": card["pack"],
        "inputs": dict(card["inputs"]),
        "agent_count": 100,
        "seed": demo_seed_for_slug(slug),
        "demo": True,
        "provider": "deepseek",
        "model": "mock",
        "base_url": None,
        "api_key": "demo-placeholder",
        "demo_case": slug,
    }

    with runs_lock:
        while len(runs) >= MAX_RUNS:
            runs.popitem(last=False)
        runs[run_id] = {"run_id": run_id, "status": "running"}

    _execute_run(run_id, run_payload)
    return RedirectResponse(url=app_url(f"/demo/result/{run_id}"), status_code=303)


@app.get("/backtests", response_class=HTMLResponse)
def backtests_page() -> HTMLResponse:
    return HTMLResponse(render_backtests_page(load_results_for_page()))


@app.get("/prediction", response_class=HTMLResponse)
def prediction_page() -> HTMLResponse:
    return HTMLResponse(render_prediction_page())


@app.post("/api/runs", status_code=202)
async def create_run(payload: Dict[str, Any] = Body(...)) -> JSONResponse:
    """Validate and enqueue a simulation run."""
    pack_slug = payload.get("pack")
    if not isinstance(pack_slug, str) or not pack_slug.strip():
        raise HTTPException(status_code=422, detail="pack is required")

    try:
        pack = get_pack(pack_slug)
    except Exception:
        pack = None

    if pack is None:
        valid_slugs = [p["slug"] for p in _public_pack_list()]
        raise HTTPException(
            status_code=422,
            detail=f"Unknown pack '{pack_slug}'. Valid packs: {', '.join(valid_slugs)}",
        )

    inputs = payload.get("inputs", {})
    if not isinstance(inputs, dict):
        raise HTTPException(status_code=422, detail="inputs must be an object mapping field names to string values")

    non_empty = [v for v in inputs.values() if isinstance(v, str) and v.strip()]
    if not non_empty:
        raise HTTPException(status_code=422, detail="At least one input field must be non-empty")

    for key, value in inputs.items():
        if not isinstance(value, str):
            raise HTTPException(status_code=422, detail="All input values must be strings")
        if len(value) > 20000:
            raise HTTPException(status_code=422, detail=f"Input field '{key}' exceeds 20000 characters")

    agent_count = payload.get("agent_count", 100)
    if agent_count not in VALID_AGENT_COUNTS:
        raise HTTPException(
            status_code=422,
            detail=f"agent_count must be one of {sorted(VALID_AGENT_COUNTS)}",
        )

    seed = payload.get("seed", 42)
    if not isinstance(seed, int) or isinstance(seed, bool):
        raise HTTPException(status_code=422, detail="seed must be an integer")

    demo = payload.get("demo", False)
    if not isinstance(demo, bool):
        raise HTTPException(status_code=422, detail="demo must be a boolean")

    provider = payload.get("provider")
    model = payload.get("model")
    base_url = payload.get("base_url")
    api_key = payload.get("api_key", "")

    if api_key is not None and not isinstance(api_key, str):
        raise HTTPException(status_code=422, detail="api_key must be a string")

    if not demo and not api_key:
        raise HTTPException(status_code=422, detail="api_key is required unless demo is true")

    if demo:
        provider = "deepseek"
        model = "mock"
        base_url = None
        api_key = "demo-placeholder"
    else:
        if not isinstance(provider, str) or provider not in PROVIDERS:
            raise HTTPException(
                status_code=422,
                detail=f"provider must be one of {', '.join(sorted(PROVIDERS))}",
            )
        if not model:
            model = DEFAULT_MODELS.get(provider)
        if not base_url:
            base_url = DEFAULT_BASE_URLS.get(provider)

    run_id = uuid.uuid4().hex

    run_payload: Dict[str, Any] = {
        "pack": pack_slug,
        "inputs": inputs,
        "agent_count": agent_count,
        "seed": seed,
        "demo": demo,
        "provider": provider,
        "model": model,
        "base_url": base_url,
        "api_key": api_key,
    }

    with runs_lock:
        while len(runs) >= MAX_RUNS:
            runs.popitem(last=False)
        runs[run_id] = {"run_id": run_id, "status": "running"}

    thread = threading.Thread(
        target=_execute_run,
        args=(run_id, run_payload),
        daemon=True,
    )
    thread.start()

    return JSONResponse(status_code=202, content={"run_id": run_id, "status": "running"})


@app.get("/api/runs/{run_id}")
def get_run(run_id: str) -> JSONResponse:
    """Return run status, or the full result when complete."""
    with runs_lock:
        entry = runs.get(run_id)

    if entry is None:
        raise HTTPException(status_code=404, detail="Run not found")

    if entry.get("status") == "running":
        return JSONResponse({"run_id": run_id, "status": "running"})

    return JSONResponse(jsonable_encoder(entry))


@app.get("/runs/{run_id}/replay", response_class=HTMLResponse)
def replay_run(run_id: str) -> HTMLResponse:
    """Render the transcript replay page for a completed run."""
    with runs_lock:
        entry = runs.get(run_id)

    result = entry if entry and entry.get("status") == "done" else None
    return HTMLResponse(render_replay_page(result, run_id))

@app.get("/runs/{run_id}/card.svg")
def run_share_card(run_id: str) -> Response:
    """Render the share card SVG for a run (branded card if unknown)."""
    with runs_lock:
        entry = runs.get(run_id)

    result = entry if entry and entry.get("status") == "done" else None
    return Response(
        render_share_card_svg(result, run_id=run_id),
        media_type="image/svg+xml",
        headers={"Content-Security-Policy": "default-src 'none'"},
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "starfish.web:app",
        host="0.0.0.0",
        port=int(os.environ.get("PORT", "8000")),
        reload=False,
    )
