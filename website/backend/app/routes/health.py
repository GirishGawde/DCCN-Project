"""
app/routes/health.py – GET /api/health

Returns:
  { "status": "ok", "engineMode": "python", "version": "1.0.0" }
"""
from flask import Blueprint, jsonify, current_app

bp = Blueprint("health", __name__, url_prefix="/api")


@bp.get("/health")
def health():
    return jsonify({
        "status": "ok",
        "engineMode": current_app.config["ENGINE_MODE"],
        "version": current_app.config["VERSION"],
    })
