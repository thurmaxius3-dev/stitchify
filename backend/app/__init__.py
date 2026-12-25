import os
from flask import Flask, jsonify
from werkzeug.exceptions import HTTPException
from .blueprints.auth import auth_bp
from .blueprints.example import example_bp
from .blueprints.health import health_bp
from .blueprints.patterns import patterns_bp
from .config import CONFIG_MAP
from .extensions import db, migrate


def create_app(config_name: str | None = None) -> Flask:
    app = Flask(__name__, instance_relative_config=True)

    env_name = config_name or os.getenv("APP_ENV") or os.getenv("FLASK_ENV") or "development"
    config_class = CONFIG_MAP.get(env_name, CONFIG_MAP["development"])
    app.config.from_object(config_class)

    app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
        "pool_pre_ping": True,
        "pool_recycle": 300,
    }

    db.init_app(app)
    migrate.init_app(app, db)

    with app.app_context():
        from . import models  # noqa: F401

    app.register_blueprint(auth_bp)
    app.register_blueprint(example_bp)
    app.register_blueprint(health_bp)
    app.register_blueprint(patterns_bp)

    @app.errorhandler(400)
    def handle_bad_request(error):
        return jsonify({
            "code": "validation_error",
            "message": error.description or "Invalid request."
        }), 400

    @app.errorhandler(404)
    def handle_not_found(error):
        return jsonify({
            "code": "not_found",
            "message": "Resource not found."
        }), 404

    @app.errorhandler(405)
    def handle_method_not_allowed(error):
        return jsonify({
            "code": "method_not_allowed",
            "message": "Method not allowed for this URL."
        }), 405

    @app.errorhandler(500)
    def handle_internal_server_error(error):
        return jsonify({
            "code": "internal_server_error",
            "message": "An unexpected error occurred."
        }), 500

    @app.errorhandler(HTTPException)
    def handle_http_exception(error):
        code = error.name.lower().replace(" ", "_") if error.name else "http_error"
        return jsonify({
            "code": code,
            "message": error.description or "Request failed."
        }), error.code or 500

    return app