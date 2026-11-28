"""
app/routes/alerts.py – GET /api/alerts?runId=17
"""
import json
from flask import Blueprint, jsonify, request
from app.db import query_all
from app.errors import ApiError

bp = Blueprint("alerts", __name__, url_prefix="/api")


@bp.get("/alerts")
def list_alerts():
    run_id = request.args.get("runId")
    if run_id is None:
        raise ApiError.invalid_input("runId query parameter is required")
    try:
        run_id = int(run_id)
    except (ValueError, TypeError):
        raise ApiError.invalid_input("runId must be an integer")

    rows = query_all(
        "SELECT id, run_id, bus_id, type, tick, message FROM alerts WHERE run_id = ? ORDER BY tick",
        (run_id,),
    )
    return jsonify([
        {
            "id":      r["id"],
            "runId":   r["run_id"],
            "busId":   r["bus_id"],
            "type":    r["type"],
            "tick":    r["tick"],
            "message": r["message"],
        }
        for r in rows
    ])
