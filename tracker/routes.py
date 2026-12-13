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
    """Verify form signing and read access to the tracker schema."""
    database_url = current_app.config["DATABASE_URL"]
    if not database_url:
        return jsonify(status="not_ready", database="not_configured"), 503
    if not current_app.secret_key:
        return jsonify(status="not_ready", configuration="incomplete"), 503

    try:
        with psycopg.connect(
            database_url,
            connect_timeout=current_app.config["DATABASE_CONNECT_TIMEOUT"],
        ) as connection:
            with connection.cursor() as cursor:
                # LIMIT 0 checks relation names and read permissions without scanning data.
                cursor.execute("""
                    SELECT 1 WHERE NOT EXISTS (
                        SELECT test_cases.version, test_cases.archived, test_steps.case_version,
                               test_runs.case_version, test_runs.case_name,
                               app_users.username, app_users.password_hash, app_users.role,
                               auth_sessions.token_hash, auth_sessions.user_id, auth_sessions.expires_at,
                               login_attempts.bucket, login_attempts.attempts, login_attempts.expires_at
                        FROM projects, epics, requirements, test_cases, test_steps,
                                      sprints, sprint_requirements, sprint_snapshots, test_runs, step_results,
                                      app_users, auth_sessions, login_attempts
                        LIMIT 0
                    )
                """)
                if cursor.fetchone() != (1,):
                    return jsonify(status="not_ready", database="unavailable"), 503
    except psycopg.Error:
        # Connection errors may contain credentials; never return or log them.
        current_app.logger.warning("Database readiness check failed.")
        return jsonify(status="not_ready", database="unavailable"), 503

    return jsonify(status="ok", database="connected"), 200
