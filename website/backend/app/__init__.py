"""
app/__init__.py – Flask application factory.

Call create_app() to get a configured Flask instance with:
  - config loaded from app.config.Config
  - database helpers attached
  - blueprints registered
  - JSON error handlers registered
"""
from flask import Flask

from .config import Config
from .db import register_db
from .errors import register_error_handlers


def create_app(config_object: type = Config) -> Flask:
    app = Flask(__name__, instance_relative_config=False)

    # ------------------------------------------------------------------ config
    app.config.from_object(config_object)

    # ------------------------------------------------------------------- CORS
    # flask-cors is optional; install it when available.
    try:
        from flask_cors import CORS
        CORS(app, resources={r"/api/*": {"origins": "*"}})
    except ImportError:
        pass  # CORS not configured; add flask-cors to requirements.txt when needed

    # ---------------------------------------------------------------- database
    register_db(app)

    # --------------------------------------------------------------- blueprints
    from .routes.health import bp as health_bp
    from .routes.routes_api import bp as routes_bp
    from .routes.runs import bp as runs_bp
    from .routes.alerts import bp as alerts_bp

    app.register_blueprint(health_bp)
    app.register_blueprint(routes_bp)
    app.register_blueprint(runs_bp)
    app.register_blueprint(alerts_bp)

    # ----------------------------------------------------------- error handlers
    register_error_handlers(app)

    return app
