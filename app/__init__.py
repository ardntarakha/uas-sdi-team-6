"""Flask application factory for the Team 6 equipment lending demo."""

import os
import logging

from flask import Flask

from .db import close_db, init_db
from .metrics import Metrics


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app_env = os.environ.get("APP_ENV", "development")
    secret_key = os.environ.get("SECRET_KEY")
    local_dev_secret = "local-development-secret-change-before-deploy"
    if app_env in {"production", "production-demo"} and (not secret_key or secret_key == local_dev_secret):
        raise RuntimeError("SECRET_KEY harus diatur untuk environment production.")
    app.config.from_mapping(
        DATABASE=os.environ.get("DATABASE_PATH", os.path.join(app.instance_path, "loans.sqlite3")),
        APP_ENV=app_env,
        APP_VERSION=os.environ.get("APP_VERSION", "0.1.0"),
        APP_COMMIT=os.environ.get("APP_COMMIT", "working-tree"),
        FAULT_INJECTION_ENABLED=os.environ.get("FAULT_INJECTION_ENABLED", "false").lower() == "true",
        SECRET_KEY=secret_key or local_dev_secret,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("SESSION_COOKIE_SECURE", "false").lower() == "true",
    )
    if test_config:
        app.config.update(test_config)

    service_logger = logging.getLogger("equipment_lending")
    if not service_logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(message)s"))
        service_logger.addHandler(handler)
    service_logger.setLevel(logging.INFO)
    service_logger.propagate = False

    app.extensions["metrics"] = Metrics()
    app.extensions["fault_active"] = False
    app.teardown_appcontext(close_db)

    from .routes import bp

    app.register_blueprint(bp)
    from .security import validate_csrf_token
    app.before_request(validate_csrf_token)
    with app.app_context():
        init_db()
    return app
