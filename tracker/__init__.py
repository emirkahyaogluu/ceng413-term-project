"""Application factory for the CENG413 tracker."""

import os
from datetime import timedelta

from flask import Flask


def create_app(test_config=None):
    """Build the app without opening a database connection at startup."""
    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY"),
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_NAME="tracker_session",
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SECURE=os.getenv("SESSION_COOKIE_SECURE", "").lower() in {"1", "true"},
        PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
        SESSION_REFRESH_EACH_REQUEST=False,
        MAX_CONTENT_LENGTH=128 * 1024,
        DATABASE_URL=os.environ.get("DATABASE_URL", ""),
        DATABASE_CONNECT_TIMEOUT=3,
    )
    if test_config is not None:
        app.config.update(test_config)

    from tracker.i18n import init_app as init_language
    from tracker.routes import bp
    from tracker.auth import bp as auth_bp, create_user, TrackerCookies
    from tracker.db import init_db
    from tracker.projects import bp as projects_bp

    app.session_interface = TrackerCookies()
    init_language(app)
    app.register_blueprint(bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(projects_bp)
    app.cli.add_command(init_db)
    app.cli.add_command(create_user)
    return app
