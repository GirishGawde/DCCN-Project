"""
app/routes/runs.py – Run lifecycle endpoints.

POST   /api/runs              create a new run
GET    /api/runs              list runs (newest first, ?limit=20)
GET    /api/runs/<id>         run detail
GET    /api/runs/<id>/timeline?strategy=selective
GET    /api/runs/<id>/board?tick=60&strategy=selective
DELETE /api/runs/<id>         delete run (cascades via FK)
"""
import json
from datetime import datetime, timezone

from flask import Blueprint, jsonify, request

from app.db import query_all, query_one, get_db
from app.errors import ApiError
from app.services import engine_adapter
from app.services.validation import validate_run_request

bp = Blueprint("runs", __name__, url_prefix="/api")

TICK_SECONDS = 5   # one tick = 5 s (matches engine-interface.md)


# ---------------------------------------------------------------------------
# POST /api/runs
# ---------------------------------------------------------------------------

@bp.post("/runs")
def create_run():
    body = request.get_json(silent=True) or {}
    params = validate_run_request(body)

    route_id = params["routeId"]
    n_buses  = params["buses"]

    # Verify route exists
    route = query_one("SELECT id, length_km FROM routes WHERE id = ?", (route_id,))
    if route is None:
        raise ApiError.not_found(f"Route {route_id} not found")

    # Pick the first n_buses buses for this route (ordered by id)
    bus_rows = query_all(
        "SELECT id, name FROM buses WHERE route_id = ? ORDER BY id LIMIT ?",
        (route_id, n_buses),
    )
    if not bus_rows:
        raise ApiError.not_found(f"No buses found for route {route_id}")

    # Build engine input bus list (evenly staggered start ticks)
    stagger = max(1, params["ticks"] // (n_buses + 1))
    bus_configs = [
        {"id": b["id"], "startTick": i * stagger}
        for i, b in enumerate(bus_rows)
    ]

    # Run simulation
    engine_out = engine_adapter.run_simulation(params, route["length_km"], bus_configs)

    # Persist run in one transaction
    db = get_db()
    created_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    params_json = json.dumps({
        "buses": n_buses,
        "ticks": params["ticks"],
        "seed":  params["seed"],
        "link":  params["link"],
    })

    cur = db.execute(
        """INSERT INTO runs (created_at, route_id, params, engine, status)
           VALUES (?, ?, ?, ?, 'done')""",
        (created_at, route_id, params_json, engine_out.get("engine", "python_engine 1.0")),
    )
    run_id = cur.lastrowid

    # run_buses join table
    for b in bus_rows:
        db.execute("INSERT INTO run_buses (run_id, bus_id) VALUES (?, ?)", (run_id, b["id"]))

    # run_results per bus per strategy
    results_raw = engine_out.get("results", {})
    for b in bus_rows:
        bid_str = str(b["id"])
        for strategy in ("none", "inorder", "selective"):
            strat_data = results_raw.get(bid_str, {}).get(strategy, {})
            db.execute(
                """INSERT INTO run_results (run_id, bus_id, strategy, metrics, shown, age_s)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (
                    run_id,
                    b["id"],
                    strategy,
                    json.dumps(strat_data.get("metrics", {})),
                    json.dumps(strat_data.get("shown", [])),
                    json.dumps(strat_data.get("ageS", [])),
                ),
            )

    # packets (from selective strategy)
    packets_raw = engine_out.get("packets", {})
    for b in bus_rows:
        bid_str = str(b["id"])
        for pkt in packets_raw.get(bid_str, []):
            db.execute(
                """INSERT INTO packets (run_id, bus_id, seq, sent_tick, arrival_tick, status)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (run_id, b["id"], pkt["seq"], pkt["sentTick"],
                 pkt.get("arrivalTick"), pkt["status"]),
            )

    # alerts
    _generate_and_save_alerts(db, run_id, bus_rows, packets_raw, params["ticks"],
                               params["link"])

    db.commit()

    # Build summary: average metrics across all buses
    summary = _build_summary(results_raw, [b["id"] for b in bus_rows])

    return jsonify({
        "id": run_id,
        "createdAt": created_at,
        "status": "done",
        "summary": summary,
    }), 201


# ---------------------------------------------------------------------------
# GET /api/runs
# ---------------------------------------------------------------------------

@bp.get("/runs")
def list_runs():
    limit = request.args.get("limit", 20)
    try:
        limit = max(1, min(int(limit), 200))
    except (ValueError, TypeError):
        limit = 20

    rows = query_all(
        "SELECT id, created_at, route_id, params FROM runs ORDER BY id DESC LIMIT ?",
        (limit,),
    )

    result = []
    for row in rows:
        run_id = row["id"]
        # Fetch aggregate metrics for quick summary
        result_rows = query_all(
            "SELECT bus_id, strategy, metrics FROM run_results WHERE run_id = ?",
            (run_id,),
        )
        raw = {}
        for rr in result_rows:
            bid_str = str(rr["bus_id"])
            if bid_str not in raw:
                raw[bid_str] = {}
            raw[bid_str][rr["strategy"]] = json.loads(rr["metrics"])
        summary = _build_summary_from_metrics(raw, list({rr["bus_id"] for rr in result_rows}))

        result.append({
            "id": run_id,
            "createdAt": row["created_at"],
            "params": json.loads(row["params"]),
            "summary": summary,
        })

    return jsonify(result)


# ---------------------------------------------------------------------------
# GET /api/runs/<id>
# ---------------------------------------------------------------------------

@bp.get("/runs/<int:run_id>")
def get_run(run_id: int):
    run = query_one("SELECT * FROM runs WHERE id = ?", (run_id,))
    if run is None:
        raise ApiError.not_found(f"Run {run_id} not found")

    # Buses
    bus_rows = query_all(
        """SELECT b.id, b.name FROM buses b
           JOIN run_buses rb ON rb.bus_id = b.id
           WHERE rb.run_id = ?
           ORDER BY b.id""",
        (run_id,),
    )

    # Per-bus per-strategy results
    result_rows = query_all(
        "SELECT bus_id, strategy, metrics FROM run_results WHERE run_id = ?",
        (run_id,),
    )
    results = {}
    for rr in result_rows:
        bid_str = str(rr["bus_id"])
        results.setdefault(bid_str, {})[rr["strategy"]] = json.loads(rr["metrics"])

    # Packet status counts per bus
    pkt_rows = query_all(
        "SELECT bus_id, status, COUNT(*) as cnt FROM packets WHERE run_id = ? GROUP BY bus_id, status",
        (run_id,),
    )
    packet_status: dict[str, dict] = {}
    for pr in pkt_rows:
        bid_str = str(pr["bus_id"])
        packet_status.setdefault(bid_str, {})[pr["status"]] = pr["cnt"]

    # Packet event logs per bus for live telemetry tracking
    pkt_detail_rows = query_all(
        "SELECT bus_id, seq, sent_tick, arrival_tick, status FROM packets WHERE run_id = ? ORDER BY bus_id, seq",
        (run_id,),
    )
    packets_by_bus: dict[str, list] = {}
    for p in pkt_detail_rows:
        bid_str = str(p["bus_id"])
        packets_by_bus.setdefault(bid_str, []).append({
            "seq": p["seq"],
            "sentTick": p["sent_tick"],
            "arrivalTick": p["arrival_tick"],
            "status": p["status"],
        })

    return jsonify({
        "id": run_id,
        "createdAt": run["created_at"],
        "params": json.loads(run["params"]),
        "buses": [{"id": b["id"], "name": b["name"]} for b in bus_rows],
        "results": results,
        "packetStatus": packet_status,
        "packets": packets_by_bus,
    })


# ---------------------------------------------------------------------------
# GET /api/runs/<id>/timeline
# ---------------------------------------------------------------------------

@bp.get("/runs/<int:run_id>/timeline")
def get_timeline(run_id: int):
    run = query_one("SELECT id FROM runs WHERE id = ?", (run_id,))
    if run is None:
        raise ApiError.not_found(f"Run {run_id} not found")

    strategy = request.args.get("strategy", "selective")
    if strategy not in ("none", "inorder", "selective"):
        raise ApiError.invalid_input("strategy must be none, inorder, or selective")

    rows = query_all(
        "SELECT bus_id, shown, age_s FROM run_results WHERE run_id = ? AND strategy = ?",
        (run_id, strategy),
    )
    if not rows:
        raise ApiError.not_found(f"No timeline data for run {run_id} strategy {strategy}")

    # Determine ticks from first row
    first_shown = json.loads(rows[0]["shown"])
    ticks = len(first_shown)

    buses_out = {}
    for row in rows:
        bid_str = str(row["bus_id"])
        buses_out[bid_str] = {
            "shown": json.loads(row["shown"]),
            "ageS":  json.loads(row["age_s"]),
        }

    return jsonify({
        "ticks": ticks,
        "tickSeconds": TICK_SECONDS,
        "buses": buses_out,
    })


# ---------------------------------------------------------------------------
# GET /api/runs/<id>/board
# ---------------------------------------------------------------------------

@bp.get("/runs/<int:run_id>/board")
def get_board(run_id: int):
    run = query_one("SELECT route_id FROM runs WHERE id = ?", (run_id,))
    if run is None:
        raise ApiError.not_found(f"Run {run_id} not found")

    strategy = request.args.get("strategy", "selective")
    if strategy not in ("none", "inorder", "selective"):
        raise ApiError.invalid_input("strategy must be none, inorder, or selective")

    try:
        tick = int(request.args.get("tick", 0))
    except (ValueError, TypeError):
        raise ApiError.invalid_input("tick must be an integer")

    # Get route stops
    stops = query_all(
        "SELECT id, name, pos FROM stops WHERE route_id = ? ORDER BY seq",
        (run["route_id"],),
    )

    # Get shown arrays for each bus at this strategy
    result_rows = query_all(
        "SELECT bus_id, shown FROM run_results WHERE run_id = ? AND strategy = ?",
        (run_id, strategy),
    )

    stops_out = []
    for row in result_rows:
        shown_list = json.loads(row["shown"])
        ticks = len(shown_list)
        if tick >= ticks:
            continue

        # Bus position: shown[tick] / ticks (from engine-interface.md §6)
        shown_seq = shown_list[tick]
        if shown_seq is None:
            bus_pos = 0.0
        else:
            bus_pos = shown_seq / ticks

        # True bus position (actual tick / ticks since it moves one unit per tick)
        actual_pos = tick / ticks

        for stop in stops:
            if stop["pos"] <= bus_pos:
                continue   # already passed
            # actual seconds to reach stop
            ticks_to_stop_actual = max(0, (stop["pos"] - actual_pos) * ticks)
            actual_s = round(ticks_to_stop_actual * TICK_SECONDS)
            # predicted seconds based on shown position
            ticks_to_stop_pred = max(0, (stop["pos"] - bus_pos) * ticks)
            predicted_s = round(ticks_to_stop_pred * TICK_SECONDS)
            stops_out.append({
                "stopId":     stop["id"],
                "name":       stop["name"],
                "busId":      row["bus_id"],
                "actualS":    actual_s,
                "predictedS": predicted_s,
            })

    return jsonify({"tick": tick, "stops": stops_out})


# ---------------------------------------------------------------------------
# DELETE /api/runs/<id>
# ---------------------------------------------------------------------------

@bp.delete("/runs/<int:run_id>")
def delete_run(run_id: int):
    run = query_one("SELECT id FROM runs WHERE id = ?", (run_id,))
    if run is None:
        raise ApiError.not_found(f"Run {run_id} not found")

    db = get_db()
    db.execute("DELETE FROM runs WHERE id = ?", (run_id,))
    db.commit()
    return "", 204


# ---------------------------------------------------------------------------
# Alert generation helper
# ---------------------------------------------------------------------------

def _generate_and_save_alerts(db, run_id: int, bus_rows, packets_raw: dict,
                               ticks: int, link_params: dict):
    """Generate offline / high_loss / outage alerts from packet data."""
    offline_timeout = 6   # ticks of silence → offline alert

    for bus in bus_rows:
        bid_str = str(bus["id"])
        bus_name = bus["name"] if str(bus["name"]).startswith("Bus") else f"Bus {bus['name']}"
        pkts = {p["seq"]: p for p in packets_raw.get(bid_str, [])}

        # Offline alert: scan for runs of lost/no-arrival ticks
        consecutive_silent = 0
        alert_raised = False
        for t in range(ticks):
            # Find packets whose sentTick == t
            pkt = next((p for p in pkts.values() if p["sentTick"] == t), None)
            if pkt is None or pkt.get("arrivalTick") is None:
                consecutive_silent += 1
            else:
                consecutive_silent = 0
                alert_raised = False
            if consecutive_silent >= offline_timeout and not alert_raised:
                db.execute(
                    "INSERT INTO alerts (run_id, bus_id, type, tick, message) VALUES (?,?,?,?,?)",
                    (run_id, bus["id"], "offline", t,
                     f"{bus_name} silent for {consecutive_silent} ticks"),
                )
                alert_raised = True

        # High loss alert: >40% loss in any 20-tick window
        pkt_list = list(pkts.values())
        window = 20
        for start in range(0, ticks - window, window):
            window_pkts = [p for p in pkt_list
                           if start <= p["sentTick"] < start + window]
            if not window_pkts:
                continue
            lost_count = sum(1 for p in window_pkts if p.get("arrivalTick") is None)
            loss_rate = lost_count / len(window_pkts)
            if loss_rate > 0.40:
                db.execute(
                    "INSERT INTO alerts (run_id, bus_id, type, tick, message) VALUES (?,?,?,?,?)",
                    (run_id, bus["id"], "high_loss", start + window // 2,
                     f"{bus_name} loss {round(loss_rate*100)}% in ticks {start}–{start+window}"),
                )

        # Outage alert: if outage was enabled
        if link_params.get("outage", {}).get("enabled"):
            start_t = link_params["outage"]["startTick"]
            db.execute(
                "INSERT INTO alerts (run_id, bus_id, type, tick, message) VALUES (?,?,?,?,?)",
                (run_id, bus["id"], "outage", start_t,
                 f"Outage active ticks {start_t}–{link_params['outage']['endTick']}"),
            )


# ---------------------------------------------------------------------------
# Summary helpers
# ---------------------------------------------------------------------------

def _build_summary(results_raw: dict, bus_ids: list[int]) -> dict:
    """Average metrics across buses for the three strategies."""
    metrics_by_strategy: dict[str, list[dict]] = {}
    for bid in bus_ids:
        bid_str = str(bid)
        for strategy in ("none", "inorder", "selective"):
            m = results_raw.get(bid_str, {}).get(strategy, {}).get("metrics", {})
            metrics_by_strategy.setdefault(strategy, []).append(m)
    return _average_metrics(metrics_by_strategy)


def _build_summary_from_metrics(raw: dict, bus_ids: list[int]) -> dict:
    metrics_by_strategy: dict[str, list[dict]] = {}
    for bid in bus_ids:
        bid_str = str(bid)
        for strategy in ("none", "inorder", "selective"):
            m = raw.get(bid_str, {}).get(strategy, {})
            metrics_by_strategy.setdefault(strategy, []).append(m)
    return _average_metrics(metrics_by_strategy)


def _average_metrics(metrics_by_strategy: dict) -> dict:
    summary = {}
    for strategy, metric_list in metrics_by_strategy.items():
        if not metric_list or not any(metric_list):
            continue
        keys = ["avgAgeS", "maxAgeS", "errorM", "deliveryPct", "overhead"]
        avg = {}
        for k in keys:
            vals = [m.get(k, 0) for m in metric_list if m]
            avg[k] = round(sum(vals) / len(vals), 2) if vals else 0
        summary[strategy] = avg
    return summary
