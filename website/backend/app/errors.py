"""
app/errors.py – ApiError class and JSON error handlers.

Error shape (from api.md):
  { "error": { "code": "invalid_input", "message": "loss must be between 0 and 60" } }

Status codes:
  400  invalid_input   – missing, wrong type, or out of range
  401  unauthorized    – login required
  404  not_found       – run or route does not exist
  502  engine_failed   – engine crashed or returned invalid output
  504  engine_timeout  – engine exceeded ENGINE_TIMEOUT_S
"""
from flask import jsonify


class ApiError(Exception):
    """Raise this anywhere in a route handler to return a structured JSON error."""

    def __init__(self, code: str, message: str, status: int):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status

    # Convenience constructors ---------------------------------------------------

    @classmethod
    def invalid_input(cls, message: str) -> "ApiError":
        return cls("invalid_input", message, 400)

    @classmethod
    def unauthorized(cls, message: str = "Login required") -> "ApiError":
        return cls("unauthorized", message, 401)

    @classmethod
    def not_found(cls, message: str = "Resource not found") -> "ApiError":
        return cls("not_found", message, 404)

    @classmethod
    def engine_failed(cls, message: str = "Engine crashed or returned invalid output") -> "ApiError":
        return cls("engine_failed", message, 502)

    @classmethod
    def engine_timeout(cls, message: str = "Engine timed out") -> "ApiError":
        return cls("engine_timeout", message, 504)

    def to_response(self):
        return jsonify({"error": {"code": self.code, "message": self.message}}), self.status


def _error_response(code: str, message: str, status: int):
    return jsonify({"error": {"code": code, "message": message}}), status


def register_error_handlers(app):
    """Attach JSON error handlers to the Flask app."""

    @app.errorhandler(ApiError)
    def handle_api_error(err: ApiError):
        return err.to_response()

    @app.errorhandler(400)
    def bad_request(err):
        return _error_response("invalid_input", str(err.description), 400)

    @app.errorhandler(401)
    def unauthorized(err):
        return _error_response("unauthorized", str(err.description), 401)

    @app.errorhandler(404)
    def not_found(err):
        return _error_response("not_found", str(err.description), 404)

    @app.errorhandler(405)
    def method_not_allowed(err):
        return _error_response("invalid_input", "Method not allowed", 405)

    @app.errorhandler(500)
    def internal_error(err):
        return _error_response("engine_failed", "Internal server error", 500)
