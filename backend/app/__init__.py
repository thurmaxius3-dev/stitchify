import os
from flask import Flask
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

    db.init_app(app)
    migrate.init_app(app, db)

    with app.app_context():
        from . import models  # noqa: F401

    app.register_blueprint(auth_bp)
    app.register_blueprint(example_bp)
    app.register_blueprint(health_bp)
    app.register_blueprint(patterns_bp)

    return app
