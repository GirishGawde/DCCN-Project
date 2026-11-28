"""
app/config.py – reads configuration from environment variables.
All values have sensible defaults so the app runs without a .env file.
"""
import os


class Config:
    # Database
    DATABASE_PATH = os.environ.get("DATABASE_PATH", "bustrack.db")

    # Engine
    ENGINE_MODE = os.environ.get("ENGINE_MODE", "python")          # 'cpp' or 'python'
    ENGINE_PATH = os.environ.get("ENGINE_PATH", "../engine/build/bus_engine.exe")
    ENGINE_TIMEOUT_S = int(os.environ.get("ENGINE_TIMEOUT_S", "10"))

    # Alert thresholds
    OFFLINE_TIMEOUT_TICKS = int(os.environ.get("OFFLINE_TIMEOUT_TICKS", "6"))

    # Server
    PORT = int(os.environ.get("PORT", "5000"))
    DEBUG = os.environ.get("FLASK_DEBUG", "0") == "1"

    # App version (returned by /api/health)
    VERSION = "1.0.0"
