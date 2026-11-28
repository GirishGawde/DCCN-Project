"""
app/services/engine_adapter.py – Engine adapter.

Chooses the C++ binary or the Python fallback based on ENGINE_MODE.
Converts validated request params into engine input format, runs the
engine, and returns the raw engine output dict.

Raises ApiError on engine failure or timeout.
"""
import json
import subprocess
from flask import current_app

from app.errors import ApiError
from . import python_engine


def run_simulation(params: dict, route_km: float, bus_configs: list[dict]) -> dict:
    """
    Run the bus simulation and return the engine output dict.

    Parameters
    ----------
    params : dict
        Validated request params from validation.validate_run_request().
    route_km : float
        Length of the route in km (from the database).
    bus_configs : list[dict]
        List of {"id": int, "startTick": int} for each bus in the run.

    Returns
    -------
    dict
        Raw engine output matching engine-interface.md §6.
        Caller is responsible for saving this to the database.
    """
    mode = current_app.config.get("ENGINE_MODE", "python")

    engine_input = _build_engine_input(params, route_km, bus_configs)

    if mode == "cpp":
        return _run_cpp(engine_input)
    else:
        return _run_python(engine_input)


# ---------------------------------------------------------------------------
# Build engine input
# ---------------------------------------------------------------------------

def _build_engine_input(params: dict, route_km: float, bus_configs: list[dict]) -> dict:
    """Convert validated request params into the engine input JSON schema (§2)."""
    lk = params["link"]
    return {
        "version": 1,
        "ticks": params["ticks"],
        "tickSeconds": 5,
        "routeKm": route_km,
        "seed": params["seed"],
        "maxAge": 5,
        "buses": bus_configs,
        "link": {
            # Engine expects fractions; API receives percentages
            "loss":        lk["loss"]      / 100.0,
            "delayTicks":  lk["delayTicks"],
            "jitterTicks": lk["jitterTicks"],
            "corrupt":     lk["corrupt"]   / 100.0,
            "duplicate":   lk["duplicate"] / 100.0,
            "outage": {
                "enabled":   lk["outage"]["enabled"],
                "startTick": lk["outage"]["startTick"],
                "endTick":   lk["outage"]["endTick"],
            },
        },
        "strategies": ["none", "inorder", "selective"],
    }


# ---------------------------------------------------------------------------
# Python fallback
# ---------------------------------------------------------------------------

def _run_python(engine_input: dict) -> dict:
    try:
        return python_engine.run(engine_input)
    except Exception as exc:
        raise ApiError.engine_failed(f"Python engine error: {exc}") from exc


# ---------------------------------------------------------------------------
# C++ binary
# ---------------------------------------------------------------------------

def _run_cpp(engine_input: dict) -> dict:
    engine_path = current_app.config.get("ENGINE_PATH", "../engine/build/bus_engine.exe")
    timeout_s   = current_app.config.get("ENGINE_TIMEOUT_S", 10)

    input_json = json.dumps(engine_input)

    try:
        proc = subprocess.run(
            [engine_path],
            input=input_json,
            capture_output=True,
            text=True,
            timeout=timeout_s,
        )
    except FileNotFoundError:
        raise ApiError.engine_failed(f"Engine binary not found: {engine_path}")
    except subprocess.TimeoutExpired:
        raise ApiError.engine_timeout(
            f"Engine exceeded {timeout_s} s timeout"
        )
    except OSError as exc:
        raise ApiError.engine_failed(f"Failed to start engine: {exc}") from exc

    if proc.returncode == 2:
        # Invalid input (engine-interface.md §1)
        msg = proc.stderr.strip() or "Engine reported invalid input"
        raise ApiError.invalid_input(msg)
    if proc.returncode != 0:
        msg = proc.stderr.strip() or f"Engine exited with code {proc.returncode}"
        raise ApiError.engine_failed(msg)

    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        raise ApiError.engine_failed(f"Engine returned invalid JSON: {exc}") from exc
