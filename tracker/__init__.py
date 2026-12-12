"""Application factory for the CENG413 tracker."""

import os

from flask import Flask


def create_app(test_config=None):
    """Build the app without opening a database connection at startup."""
    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY"),
        SESSION_COOKIE_SAMESITE="Lax",
        MAX_CONTENT_LENGTH=128 * 1024,
        DATABASE_URL=os.environ.get("DATABASE_URL", ""),
        DATABASE_CONNECT_TIMEOUT=3,
    )
    if test_config is not None:
        app.config.update(test_config)

    from tracker.routes import bp
    from tracker.db import init_db
    from tracker.projects import bp as projects_bp

    app.register_blueprint(bp)
    app.register_blueprint(projects_bp)
    app.cli.add_command(init_db)
    return app
