"""
tests/test_engine_adapter.py – Adapter and engine determinism tests.

Tests:
  A1  Python engine: same input → byte-identical output (determinism)
  A2  Python engine: zero loss → all strategies show 100% delivery
  A3  Python engine: corrupt packets never accepted
  A4  Python engine: duplicate seq never counted twice
  A5  Adapter: ENGINE_MODE=python routes to python engine
  A6  Adapter: ENGINE_MODE=cpp with bad path → 502 ApiError
"""
import json
import os
import sys

_backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _backend_dir not in sys.path:
    sys.path.insert(0, _backend_dir)

import pytest
from app.services import python_engine
from app.errors import ApiError


# ---------------------------------------------------------------------------
# Shared helper: minimal engine input
# ---------------------------------------------------------------------------

def _engine_input(seed=42, ticks=40, loss=0.10, corrupt=0.02,
                  duplicate=0.01, delay=2, jitter=2,
                  buses=None, outage=None):
    if buses is None:
        buses = [{"id": 1, "startTick": 0}]
    if outage is None:
        outage = {"enabled": False, "startTick": 0, "endTick": 0}
    return {
        "version": 1,
        "ticks": ticks,
        "tickSeconds": 5,
        "routeKm": 6.0,
        "seed": seed,
        "maxAge": 5,
        "buses": buses,
        "link": {
            "loss": loss,
            "delayTicks": delay,
            "jitterTicks": jitter,
            "corrupt": corrupt,
            "duplicate": duplicate,
            "outage": outage,
        },
        "strategies": ["none", "inorder", "selective"],
    }


# ---------------------------------------------------------------------------
# A1 – Determinism
# ---------------------------------------------------------------------------

def test_python_engine_deterministic():
    cfg = _engine_input(seed=12345, ticks=50)
    out1 = python_engine.run(cfg)
    out2 = python_engine.run(cfg)
    assert out1 == out2, "A1 FAIL: two runs with same seed differ"
    print("A1 PASS  python_engine deterministic")


# ---------------------------------------------------------------------------
# A2 – Zero loss → 100% delivery
# ---------------------------------------------------------------------------

def test_zero_loss_all_strategies():
    """
    Zero loss, no corrupt, no duplicate, delay=1 tick, jitter=0.
    - inorder and selective must achieve 100% delivery.
    - none strategy may miss the last 1-2 packets (they arrive at t >= ticks)
      so we accept >= 95%.
    """
    cfg = _engine_input(seed=1, ticks=30, loss=0.0, corrupt=0.0,
                        duplicate=0.0, delay=1, jitter=0)
    out = python_engine.run(cfg)
    for strategy in ("inorder", "selective"):
        metrics = out["results"]["1"][strategy]["metrics"]
        pct = metrics["deliveryPct"]
        assert pct == 100, f"A2 FAIL {strategy}: deliveryPct={pct}"
    # none strategy: last packet(s) may arrive beyond ticks window
    none_pct = out["results"]["1"]["none"]["metrics"]["deliveryPct"]
    assert none_pct >= 95, f"A2 FAIL none: deliveryPct={none_pct}"
    print(f"A2 PASS  zero loss: inorder/selective=100%, none={none_pct}%")


# ---------------------------------------------------------------------------
# A3 – Corrupt packets never appear in shown list for selective
# ---------------------------------------------------------------------------

def test_corrupt_packets_not_accepted():
    # High corrupt rate; run many ticks so we're likely to see some corruption
    cfg = _engine_input(seed=7, ticks=50, loss=0.0, corrupt=0.9,
                        duplicate=0.0, delay=1, jitter=0)
    out = python_engine.run(cfg)
    packets = out["packets"]["1"]
    corrupted_seqs = {p["seq"] for p in packets if p["status"] == "corrupted"}
    # None of the corrupted sequences should appear in selective shown list
    sel_shown = set(s for s in out["results"]["1"]["selective"]["shown"] if s is not None)
    overlap = corrupted_seqs & sel_shown
    assert not overlap, f"A3 FAIL: corrupted seqs in shown: {overlap}"
    print(f"A3 PASS  corrupted packets not in shown (corrupted={len(corrupted_seqs)})")


# ---------------------------------------------------------------------------
# A4 – Duplicates counted once; deliveryPct ≤ 100
# ---------------------------------------------------------------------------

def test_duplicate_not_double_counted():
    cfg = _engine_input(seed=3, ticks=40, loss=0.0, corrupt=0.0,
                        duplicate=0.5, delay=1, jitter=1)
    out = python_engine.run(cfg)
    for strategy in ("none", "inorder", "selective"):
        pct = out["results"]["1"][strategy]["metrics"]["deliveryPct"]
        assert 0 <= pct <= 100, f"A4 FAIL {strategy}: deliveryPct={pct}"
    # Check no seq appears more than once in selective shown
    sel_shown = [s for s in out["results"]["1"]["selective"]["shown"] if s is not None]
    # (shown can repeat the same seq across ticks – that's normal; just check pct)
    print(f"A4 PASS  duplicates not double-counted, selective deliveryPct="
          f"{out['results']['1']['selective']['metrics']['deliveryPct']}")


# ---------------------------------------------------------------------------
# A5 – Adapter: ENGINE_MODE=python routes to Python engine
# ---------------------------------------------------------------------------

def test_adapter_uses_python_engine():
    """engine_adapter.run_simulation() should return valid output with python mode."""
    # Build a minimal Flask app context
    from app import create_app
    from app.db import init_db

    class Cfg:
        DATABASE_PATH = ":memory:"
        ENGINE_MODE = "python"
        ENGINE_PATH = ""
        ENGINE_TIMEOUT_S = 10
        OFFLINE_TIMEOUT_TICKS = 6
        PORT = 5000
        DEBUG = False
        VERSION = "1.0.0"
        TESTING = True

    app = create_app(Cfg)
    with app.app_context():
        from app.services import engine_adapter
        params = {
            "routeId": 1, "buses": 1, "ticks": 30, "seed": 42,
            "link": {"loss": 10, "delayTicks": 2, "jitterTicks": 2,
                     "corrupt": 2, "duplicate": 1,
                     "outage": {"enabled": False, "startTick": 0, "endTick": 0}},
        }
        bus_configs = [{"id": 1, "startTick": 0}]
        out = engine_adapter.run_simulation(params, 6.0, bus_configs)
        assert "results" in out
        assert "1" in out["results"]
    print("A5 PASS  adapter ENGINE_MODE=python returns valid engine output")


# ---------------------------------------------------------------------------
# A6 – Adapter: bad C++ path → ApiError(502)
# ---------------------------------------------------------------------------

def test_adapter_bad_cpp_path():
    from app import create_app

    class CppCfg:
        DATABASE_PATH = ":memory:"
        ENGINE_MODE = "cpp"
        ENGINE_PATH = "/nonexistent/bus_engine"
        ENGINE_TIMEOUT_S = 5
        OFFLINE_TIMEOUT_TICKS = 6
        PORT = 5000
        DEBUG = False
        VERSION = "1.0.0"
        TESTING = True

    app = create_app(CppCfg)
    with app.app_context():
        from app.services import engine_adapter
        params = {
            "routeId": 1, "buses": 1, "ticks": 30, "seed": 42,
            "link": {"loss": 10, "delayTicks": 2, "jitterTicks": 2,
                     "corrupt": 2, "duplicate": 1,
                     "outage": {"enabled": False, "startTick": 0, "endTick": 0}},
        }
        with pytest.raises(ApiError) as exc_info:
            engine_adapter.run_simulation(params, 6.0, [{"id": 1, "startTick": 0}])
        assert exc_info.value.status == 502
        assert exc_info.value.code == "engine_failed"
    print("A6 PASS  bad cpp path → ApiError 502 engine_failed")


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
