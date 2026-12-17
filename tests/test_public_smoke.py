"""FastAPI smoke tests for the public Starfish web app."""

from __future__ import annotations

import time

from fastapi.testclient import TestClient

from starfish.web import app

client = TestClient(app)


def test_healthz():
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_api_packs_github_only():
    response = client.get("/api/packs")
    assert response.status_code == 200
    packs = response.json()
    assert [pack["slug"] for pack in packs] == ["github"]


def test_run_pages_have_favicon_marker():
    for path in ["/", "/run"]:
        response = client.get(path)
        assert response.status_code == 200
        assert "data:image/svg+xml" in response.text


def test_backtests_and_prediction_pages():
    assert client.get("/backtests").status_code == 200
    assert client.get("/prediction").status_code == 200


def _build_github_inputs() -> dict[str, str]:
    """Build demo inputs based on the public github pack field definitions."""
    packs = client.get("/api/packs").json()
    assert len(packs) == 1
    pack = packs[0]
    fields = pack.get("input_fields", [])
    inputs: dict[str, str] = {}

    for field in fields:
        if isinstance(field, dict):
            name = field.get("name") or field.get("slug") or field.get("field") or "repo"
        else:
            name = str(field)
        inputs[name] = "A public example repository: https://github.com/example/example"

    if not inputs:
        inputs = {
            "repo": "https://github.com/example/example",
            "readme": "A project about going viral on purpose.",
        }

    return inputs


def test_demo_run_and_replay():
    payload = {
        "pack": "github",
        "inputs": _build_github_inputs(),
        "agent_count": 100,
        "seed": 42,
        "demo": True,
    }

    response = client.post("/api/runs", json=payload)
    assert response.status_code == 202, response.text
    run_id = response.json()["run_id"]
    assert response.json()["status"] == "running"

    data = None
    for _ in range(200):
        response = client.get(f"/api/runs/{run_id}")
        assert response.status_code == 200
        data = response.json()
        if data["status"] == "failed":
            raise AssertionError(f"Run failed: {data.get('error')}")
        if data["status"] == "done":
            break
        time.sleep(0.05)
    else:
        raise AssertionError("Run did not finish in time")

    assert data is not None
    days = [point.get("day") for point in data.get("curve", []) if isinstance(point, dict)]
    for expected in (1, 3, 7):
        assert expected in days, f"Curve days {days} missing {expected}"

    replay = client.get(f"/runs/{run_id}/replay")
    assert replay.status_code == 200


def test_unknown_pack_returns_422():
    payload = {
        "pack": "unknown-pack",
        "inputs": {"repo": "x"},
        "agent_count": 100,
        "demo": True,
    }
    response = client.post("/api/runs", json=payload)
    assert response.status_code == 422
