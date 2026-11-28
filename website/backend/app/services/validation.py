"""
app/services/validation.py – Validate and clamp POST /api/runs request body.

Ranges from api.md:
  buses         1–10        default 1
  ticks         30–300      default 120
  loss          0–60  (%)   default 10
  delayTicks    0–10        default 2
  jitterTicks   0–10        default 3
  corrupt       0–30  (%)   default 2
  duplicate     0–20  (%)   default 1
  seed          integer     default 42

Raises ApiError(400) on validation failure.
Returns a normalised dict ready for the engine adapter.
"""
from app.errors import ApiError


_DEFAULTS = {
    "buses": 1,
    "ticks": 120,
    "seed": 42,
    "link": {
        "loss": 10,
        "delayTicks": 2,
        "jitterTicks": 3,
        "corrupt": 2,
        "duplicate": 1,
        "outage": {"enabled": False, "startTick": 0, "endTick": 0},
    },
}

_INT_RANGES = {
    "buses":      (1, 10),
    "ticks":      (30, 300),
    "delayTicks": (0, 10),
    "jitterTicks":(0, 10),
}

_PCT_RANGES = {
    "loss":      (0, 60),
    "corrupt":   (0, 30),
    "duplicate": (0, 20),
}


def _require_int(value, name: str) -> int:
    try:
        v = int(value)
    except (TypeError, ValueError):
        raise ApiError.invalid_input(f"{name} must be an integer")
    return v


def _require_number(value, name: str) -> float:
    try:
        v = float(value)
    except (TypeError, ValueError):
        raise ApiError.invalid_input(f"{name} must be a number")
    return v


def validate_run_request(body: dict) -> dict:
    """
    Validate and normalise a POST /api/runs request body.

    Returns a dict suitable for engine_adapter.run_simulation().
    All link values are converted from percentages to fractions for the engine.
    """
    if not isinstance(body, dict):
        raise ApiError.invalid_input("Request body must be a JSON object")

    # routeId
    route_id = body.get("routeId")
    if route_id is None:
        raise ApiError.invalid_input("routeId is required")
    route_id = _require_int(route_id, "routeId")
    if route_id < 1:
        raise ApiError.invalid_input("routeId must be a positive integer")

    # buses
    buses_val = body.get("buses", _DEFAULTS["buses"])
    buses_val = _require_int(buses_val, "buses")
    lo, hi = _INT_RANGES["buses"]
    if not (lo <= buses_val <= hi):
        raise ApiError.invalid_input(f"buses must be between {lo} and {hi}")

    # ticks
    ticks_val = body.get("ticks", _DEFAULTS["ticks"])
    ticks_val = _require_int(ticks_val, "ticks")
    lo, hi = _INT_RANGES["ticks"]
    if not (lo <= ticks_val <= hi):
        raise ApiError.invalid_input(f"ticks must be between {lo} and {hi}")

    # seed
    seed_val = body.get("seed", _DEFAULTS["seed"])
    seed_val = _require_int(seed_val, "seed")

    # link
    link_in = body.get("link", {})
    if not isinstance(link_in, dict):
        raise ApiError.invalid_input("link must be a JSON object")

    defaults_link = _DEFAULTS["link"]

    def get_link_int(key):
        v = link_in.get(key, defaults_link[key])
        v = _require_int(v, key)
        lo, hi = _INT_RANGES[key]
        if not (lo <= v <= hi):
            raise ApiError.invalid_input(f"{key} must be between {lo} and {hi}")
        return v

    def get_link_pct(key):
        v = link_in.get(key, defaults_link[key])
        v = _require_number(v, key)
        lo, hi = _PCT_RANGES[key]
        if not (lo <= v <= hi):
            raise ApiError.invalid_input(f"{key} must be between {lo} and {hi}")
        return v

    delay_ticks  = get_link_int("delayTicks")
    jitter_ticks = get_link_int("jitterTicks")
    loss_pct     = get_link_pct("loss")
    corrupt_pct  = get_link_pct("corrupt")
    dup_pct      = get_link_pct("duplicate")

    # outage
    outage_in = link_in.get("outage", defaults_link["outage"])
    if not isinstance(outage_in, dict):
        raise ApiError.invalid_input("link.outage must be a JSON object")
    outage_enabled    = bool(outage_in.get("enabled", False))
    outage_start_tick = _require_int(outage_in.get("startTick", 0), "outage.startTick")
    outage_end_tick   = _require_int(outage_in.get("endTick", 0),   "outage.endTick")
    if outage_enabled and outage_start_tick > outage_end_tick:
        raise ApiError.invalid_input("outage.startTick must be <= outage.endTick")

    return {
        "routeId": route_id,
        "buses": buses_val,
        "ticks": ticks_val,
        "seed": seed_val,
        "link": {
            "loss":         loss_pct,
            "delayTicks":   delay_ticks,
            "jitterTicks":  jitter_ticks,
            "corrupt":      corrupt_pct,
            "duplicate":    dup_pct,
            "outage": {
                "enabled":    outage_enabled,
                "startTick":  outage_start_tick,
                "endTick":    outage_end_tick,
            },
        },
    }
