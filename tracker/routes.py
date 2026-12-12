"""HTTP entry points and independent liveness/readiness checks."""

import psycopg
from flask import Blueprint, current_app, jsonify, redirect, request, url_for

bp = Blueprint("main", __name__)


@bp.get("/")
def index():
    if request.accept_mimetypes.best_match(["application/json", "text/html"]) == "text/html":
        return redirect(url_for("projects.index"))
    return jsonify(
        name="Requirements, Sprints and Tests Tracker",
        stage="projects-and-epics",
        projects=url_for("projects.index"),
        links={
            "health": url_for("main.health"),
            "ready": url_for("main.ready"),
        },
    )


@bp.get("/healthz")
def health():
    """Report whether the HTTP process can serve a request."""
    return jsonify(status="ok"), 200


@bp.get("/readyz")
def ready():
    """Report readiness only after a successful PostgreSQL query."""
    database_url = current_app.config["DATABASE_URL"]
    if not database_url:
        return jsonify(status="not_ready", database="not_configured"), 503

    try:
        with psycopg.connect(
            database_url,
            connect_timeout=current_app.config["DATABASE_CONNECT_TIMEOUT"],
        ) as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                if cursor.fetchone() != (1,):
                    return jsonify(status="not_ready", database="unavailable"), 503
    except psycopg.Error:
        # Connection errors may contain credentials; never return or log them.
        current_app.logger.warning("Database readiness check failed.")
        return jsonify(status="not_ready", database="unavailable"), 503

    return jsonify(status="ok", database="connected"), 200
