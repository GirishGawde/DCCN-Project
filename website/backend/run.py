"""
run.py – Start the Flask development server (and optionally serve frontend/dist).

Usage:
    python run.py               # development
    FLASK_DEBUG=1 python run.py # development with auto-reload

In demo / submission mode the Flask app also serves the built frontend:
    python run.py               # after `npm run build` in frontend/
"""
import os
from pathlib import Path

from app import create_app

app = create_app()


# ---------------------------------------------------------------------------
# Optional: serve the built frontend in demo mode
# ---------------------------------------------------------------------------
frontend_dist = Path(__file__).parent.parent / "frontend" / "dist"

if frontend_dist.is_dir():
    from flask import send_from_directory

    @app.route("/", defaults={"path": ""})
    @app.route("/<path:path>")
    def serve_frontend(path):
        file_path = frontend_dist / path
        if path and file_path.is_file():
            return send_from_directory(frontend_dist, path)
        # SPA fallback – return index.html for all unknown paths
        return send_from_directory(frontend_dist, "index.html")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    port = app.config["PORT"]
    debug = app.config["DEBUG"]
    print(f"Starting Live Bus Tracker backend on http://127.0.0.1:{port}")
    print(f"  ENGINE_MODE = {app.config['ENGINE_MODE']}")
    print(f"  DATABASE    = {Path(app.config['DATABASE_PATH']).resolve()}")
    if frontend_dist.is_dir():
        print(f"  Serving frontend from {frontend_dist}")
    app.run(host="127.0.0.1", port=port, debug=debug)
