"""Flask application factory for the Team 6 equipment lending demo."""

import os
import logging
import logging

from flask import Flask

from .db import close_db, init_db
from .metrics import Metrics


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        DATABASE=os.environ.get("DATABASE_PATH", os.path.join(app.instance_path, "loans.sqlite3")),
        APP_ENV=os.environ.get("APP_ENV", "development"),
        APP_VERSION=os.environ.get("APP_VERSION", "0.1.0"),
        APP_COMMIT=os.environ.get("APP_COMMIT", "working-tree"),
        FAULT_INJECTION_ENABLED=os.environ.get("FAULT_INJECTION_ENABLED", "false").lower() == "true",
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

    service_logger = logging.getLogger("equipment_lending")
    if not service_logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(message)s"))
        service_logger.addHandler(handler)
    service_logger.setLevel(logging.INFO)
    service_logger.propagate = False

    app.extensions["metrics"] = Metrics()
    app.teardown_appcontext(close_db)

    from .routes import bp

    app.register_blueprint(bp)
    with app.app_context():
        init_db()
    return app
