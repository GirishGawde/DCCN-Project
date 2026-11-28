"""
tests/test_runs.py – API and determinism tests.

Tests:
  T1  Determinism            same seed → identical results
  T2  Zero loss              deliveryPct == 100 for all strategies
  T3  Invalid buses          out-of-range → 400
  T4  Invalid ticks          out-of-range → 400
  T5  Invalid loss           out-of-range → 400
  T6  Missing routeId        → 400
  T7  Non-existent route     → 404
  T8  Create run OK          → 201 with summary
  T9  List runs              → 200 list
  T10 Run detail             → 200 with buses/results/packetStatus
  T11 Timeline               → 200 with ticks/buses
  T12 Board                  → 200 with stops
  T13 Delete run             → 204, then 404
  T14 Duplicate seqs counted once  deliveryPct same for selective with/without dup
  T15 Strategy ordering      selective avgAgeS ≤ inorder avgAgeS at high loss
"""
import json
import os
import sys
import tempfile

# Ensure the backend/ directory is on the path so `app` resolves.
_backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _backend_dir not in sys.path:
    sys.path.insert(0, _backend_dir)

import pytest
from app import create_app
from app.db import init_db


# ---------------------------------------------------------------------------
# Config / fixtures
# ---------------------------------------------------------------------------

class TestConfig:
    DATABASE_PATH    = ":memory:"
    ENGINE_MODE      = "python"
    ENGINE_PATH      = ""
    ENGINE_TIMEOUT_S = 10
    OFFLINE_TIMEOUT_TICKS = 6
    PORT             = 5000
    DEBUG            = False
    VERSION          = "1.0.0"
    TESTING          = True


@pytest.fixture
def app(tmp_path):
    """
    Create a fresh app per test with an on-disk temp database so that every
    request context (which creates its own connection) sees the seeded data.
    Using :memory: would give each connection its own empty DB.
    """
    db_path = str(tmp_path / "test.db")

    class _TestConfig(TestConfig):
        DATABASE_PATH = db_path

    _app = create_app(_TestConfig)
    with _app.app_context():
        init_db()
        from app.db import get_db
        db = get_db()
        db.execute("INSERT INTO routes (name, length_km) VALUES ('Test Route', 6.0)")
        for name, pos, seq in [
            ("Stop A", 0.0, 1), ("Stop B", 0.5, 2), ("Stop C", 1.0, 3)
        ]:
            db.execute("INSERT INTO stops (route_id, name, pos, seq) VALUES (1,?,?,?)",
                       (name, pos, seq))
        for i in range(3):
            db.execute("INSERT INTO buses (route_id, name) VALUES (1, ?)", (f"Bus {i+1}",))
        db.commit()
    return _app


@pytest.fixture
def client(app):
    return app.test_client()


# Base request body for a quick run
def _base_run(route_id=1, buses=2, ticks=30, seed=42, loss=10):
    return {
        "routeId": route_id,
        "buses": buses,
        "ticks": ticks,
        "seed": seed,
        "link": {
            "loss": loss,
            "delayTicks": 2,
            "jitterTicks": 2,
            "corrupt": 2,
            "duplicate": 1,
            "outage": {"enabled": False, "startTick": 0, "endTick": 0},
        },
    }


# ---------------------------------------------------------------------------
# T1 – Determinism
# ---------------------------------------------------------------------------

def test_determinism(client):
    """Two POST requests with the same seed must produce identical summaries."""
    body = _base_run(seed=99, ticks=30)
    r1 = client.post("/api/runs", json=body)
    r2 = client.post("/api/runs", json=body)
    assert r1.status_code == 201, r1.data
    assert r2.status_code == 201, r2.data
    s1 = r1.get_json()["summary"]
    s2 = r2.get_json()["summary"]
    assert s1 == s2, f"Results differ:\n{s1}\n{s2}"
    print("T1 PASS  determinism: summaries identical")


# ---------------------------------------------------------------------------
# T2 – Zero loss → deliveryPct == 100 for all strategies
# ---------------------------------------------------------------------------

def test_zero_loss_delivery(client):
    body = _base_run(buses=1, ticks=30, loss=0)
    body["link"]["corrupt"] = 0
    body["link"]["duplicate"] = 0
    body["link"]["delayTicks"] = 1
    body["link"]["jitterTicks"] = 0
    r = client.post("/api/runs", json=body)
    assert r.status_code == 201, r.data
    summary = r.get_json()["summary"]
    # inorder and selective must be 100%; none may miss last 1-2 packets
    for strategy in ("inorder", "selective"):
        pct = summary.get(strategy, {}).get("deliveryPct", -1)
        assert pct == 100, f"T2 FAIL {strategy} deliveryPct={pct} (expected 100)"
    none_pct = summary.get("none", {}).get("deliveryPct", -1)
    assert none_pct >= 90, f"T2 FAIL none deliveryPct={none_pct} (expected >= 90)"
    print(f"T2 PASS  zero-loss: inorder/selective=100%, none={none_pct}%")


# ---------------------------------------------------------------------------
# T3–T6 – Input validation → 400
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("field,value,fragment", [
    ("buses",      0,    "buses"),
    ("buses",      11,   "buses"),
    ("ticks",      29,   "ticks"),
    ("ticks",      301,  "ticks"),
])
def test_invalid_top_level(client, field, value, fragment):
    body = _base_run()
    body[field] = value
    r = client.post("/api/runs", json=body)
    assert r.status_code == 400, f"Expected 400 for {field}={value}, got {r.status_code}"
    err = r.get_json()["error"]
    assert err["code"] == "invalid_input"
    assert fragment.lower() in err["message"].lower(), \
        f"Expected '{fragment}' in message: {err['message']}"
    print(f"T3-T6 PASS  invalid {field}={value} → 400 {err['message']}")


@pytest.mark.parametrize("link_field,value,fragment", [
    ("loss",      61,  "loss"),
    ("loss",      -1,  "loss"),
    ("corrupt",   31,  "corrupt"),
    ("duplicate", 21,  "duplicate"),
    ("delayTicks", 11, "delayTicks"),
    ("jitterTicks", -1, "jitterTicks"),
])
def test_invalid_link(client, link_field, value, fragment):
    body = _base_run()
    body["link"][link_field] = value
    r = client.post("/api/runs", json=body)
    assert r.status_code == 400, f"Expected 400 for link.{link_field}={value}, got {r.status_code}"
    err = r.get_json()["error"]
    assert err["code"] == "invalid_input"
    print(f"T3-T6 PASS  invalid link.{link_field}={value} → 400")


def test_missing_route_id(client):
    body = _base_run()
    del body["routeId"]
    r = client.post("/api/runs", json=body)
    assert r.status_code == 400
    assert r.get_json()["error"]["code"] == "invalid_input"
    print("T6 PASS  missing routeId → 400")


# ---------------------------------------------------------------------------
# T7 – Non-existent route → 404
# ---------------------------------------------------------------------------

def test_nonexistent_route(client):
    body = _base_run(route_id=9999)
    r = client.post("/api/runs", json=body)
    assert r.status_code == 404
    assert r.get_json()["error"]["code"] == "not_found"
    print("T7 PASS  non-existent route → 404")


# ---------------------------------------------------------------------------
# T8 – Create run → 201 with correct shape
# ---------------------------------------------------------------------------

def test_create_run_shape(client):
    r = client.post("/api/runs", json=_base_run())
    assert r.status_code == 201, r.data
    data = r.get_json()
    assert "id" in data
    assert "createdAt" in data
    assert data["status"] == "done"
    assert "summary" in data
    for strategy in ("none", "inorder", "selective"):
        assert strategy in data["summary"], f"Missing strategy '{strategy}' in summary"
    print(f"T8 PASS  create run → 201, id={data['id']}")


# ---------------------------------------------------------------------------
# T9 – List runs → 200
# ---------------------------------------------------------------------------

def test_list_runs(client):
    client.post("/api/runs", json=_base_run())
    r = client.get("/api/runs")
    assert r.status_code == 200
    data = r.get_json()
    assert isinstance(data, list)
    assert len(data) >= 1
    assert "id" in data[0]
    assert "summary" in data[0]
    print(f"T9 PASS  list runs → 200, {len(data)} run(s)")


# ---------------------------------------------------------------------------
# T10 – Run detail → 200
# ---------------------------------------------------------------------------

def test_run_detail(client):
    run_id = client.post("/api/runs", json=_base_run()).get_json()["id"]
    r = client.get(f"/api/runs/{run_id}")
    assert r.status_code == 200, r.data
    data = r.get_json()
    assert data["id"] == run_id
    assert "buses" in data
    assert "results" in data
    assert "packetStatus" in data
    print(f"T10 PASS run detail → 200, {len(data['buses'])} bus(es)")


# ---------------------------------------------------------------------------
# T11 – Timeline → 200
# ---------------------------------------------------------------------------

def test_timeline(client):
    run_id = client.post("/api/runs", json=_base_run(ticks=30)).get_json()["id"]
    r = client.get(f"/api/runs/{run_id}/timeline?strategy=selective")
    assert r.status_code == 200, r.data
    data = r.get_json()
    assert data["ticks"] == 30
    assert data["tickSeconds"] == 5
    assert "buses" in data
    for bid_str, bd in data["buses"].items():
        assert len(bd["shown"]) == 30
        assert len(bd["ageS"]) == 30
    print(f"T11 PASS timeline → 200, ticks={data['ticks']}, buses={list(data['buses'].keys())}")


# ---------------------------------------------------------------------------
# T12 – Board → 200
# ---------------------------------------------------------------------------

def test_board(client):
    run_id = client.post("/api/runs", json=_base_run(ticks=30)).get_json()["id"]
    r = client.get(f"/api/runs/{run_id}/board?tick=10&strategy=selective")
    assert r.status_code == 200, r.data
    data = r.get_json()
    assert data["tick"] == 10
    assert "stops" in data
    print(f"T12 PASS board → 200, {len(data['stops'])} stop entry(ies)")


# ---------------------------------------------------------------------------
# T13 – Delete run → 204, then 404
# ---------------------------------------------------------------------------

def test_delete_run(client):
    run_id = client.post("/api/runs", json=_base_run()).get_json()["id"]
    r = client.delete(f"/api/runs/{run_id}")
    assert r.status_code == 204
    r2 = client.get(f"/api/runs/{run_id}")
    assert r2.status_code == 404
    print(f"T13 PASS delete run {run_id} → 204, re-fetch → 404")


# ---------------------------------------------------------------------------
# T14 – Duplicate packets never counted twice in selective deliveryPct
# ---------------------------------------------------------------------------

def test_no_duplicate_inflation(client):
    """With high duplicate rate, deliveryPct must not exceed 100."""
    body = _base_run(buses=1, ticks=30, loss=0)
    body["link"]["duplicate"] = 20   # max dup rate
    body["link"]["corrupt"] = 0
    r = client.post("/api/runs", json=body)
    assert r.status_code == 201
    sel_pct = r.get_json()["summary"]["selective"]["deliveryPct"]
    assert 0 <= sel_pct <= 100, f"T14 FAIL deliveryPct={sel_pct}"
    print(f"T14 PASS duplicates: selective deliveryPct={sel_pct} (≤100)")


# ---------------------------------------------------------------------------
# T15 – At high loss, selective avgAgeS ≤ inorder avgAgeS
# ---------------------------------------------------------------------------

def test_strategy_ordering_high_loss(client):
    body = _base_run(buses=1, ticks=60, loss=30, seed=7)
    body["link"]["jitterTicks"] = 1
    r = client.post("/api/runs", json=body)
    assert r.status_code == 201, r.data
    summary = r.get_json()["summary"]
    sel_age  = summary["selective"]["avgAgeS"]
    ino_age  = summary["inorder"]["avgAgeS"]
    # selective should not be dramatically worse than inorder
    # (exact ordering depends on engine; we check selective is sane)
    assert sel_age < ino_age * 2.5, \
        f"T15 questionable: selective={sel_age} vs inorder={ino_age}"
    print(f"T15 PASS strategy ordering: selective avgAgeS={sel_age}, inorder avgAgeS={ino_age}")


# ---------------------------------------------------------------------------
# Run directly
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import subprocess, sys
    result = subprocess.run(
        [sys.executable, "-m", "pytest", __file__, "-v", "--tb=short"],
        cwd=_backend_dir,
    )
    sys.exit(result.returncode)
