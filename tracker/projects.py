"""Project and epic screens, including the forms that write to PostgreSQL."""

from hmac import compare_digest
from secrets import token_urlsafe

import psycopg
from flask import Blueprint, abort, current_app, redirect, render_template, request, session, url_for
from werkzeug.exceptions import ServiceUnavailable

from tracker.db import connect, project_row
from tracker.cases import bp as cases_bp
from tracker.sprints import STATES, available_sprints, bp as sprints_bp, is_completed, sprint_context
from tracker.results import requirement_states

bp = Blueprint("projects", __name__, url_prefix="/projects")
bp.register_blueprint(cases_bp)
bp.register_blueprint(sprints_bp)
PRIORITIES = {"high": "Yüksek", "medium": "Orta", "low": "Düşük"}


@bp.before_request
def check_form_token():
    if not current_app.secret_key:
        raise ServiceUnavailable("Formları kullanmak için SECRET_KEY tanımlanmalı.")
    if request.method == "POST":
        expected = session.get("form_token")
        submitted = request.form.get("form_token", "")
        if not expected or not compare_digest(expected.encode(), submitted.encode()):
            abort(400, "Formun süresi dolmuş. Sayfayı yenileyip tekrar dene.")
    elif "form_token" not in session:
        session["form_token"] = token_urlsafe(32)


@bp.context_processor
def form_context():
    return {"priorities": PRIORITIES, "form_token": session.get("form_token", "")}


@bp.errorhandler(psycopg.OperationalError)
@bp.errorhandler(psycopg.errors.UndefinedTable)
@bp.errorhandler(ServiceUnavailable)
def unavailable(error):
    return render_template("unavailable.html"), 503


def epic_row(conn, project_id, epic_id):
    epic = conn.execute(
        "SELECT * FROM epics WHERE project_id = %s AND id = %s", (project_id, epic_id)
    ).fetchone()
    if epic is None:
        abort(404)
    return epic


def read_form(is_epic):
    data = {key: request.form.get(key, "").strip() for key in ("name", "description")}
    errors = {}
    if not 1 <= len(data["name"]) <= 120 or "\x00" in data["name"]:
        errors["name"] = "1 ile 120 karakter arasında bir ad gir."
    if len(data["description"]) > 2000 or "\x00" in data["description"]:
        errors["description"] = "En fazla 2000 karakterlik bir açıklama gir."
    if is_epic:
        data["priority"] = request.form.get("priority", "")
        if data["priority"] not in PRIORITIES:
            errors["priority"] = "Listeden bir öncelik seç."
    return data, errors


@bp.get("/")
def index():
    archived = request.args.get("view") == "archived"
    with connect() as conn:
        projects = conn.execute(
            """SELECT p.*, count(e.id) AS epic_count
               FROM projects p LEFT JOIN epics e ON e.project_id = p.id AND NOT e.archived
               WHERE p.archived = %s GROUP BY p.id ORDER BY p.id DESC""", (archived,)
        ).fetchall()
    return render_template("projects.html", projects=projects, archived=archived)


@bp.get("/<int:project_id>")
def detail(project_id):
    archived = request.args.get("view") == "archived"
    with connect() as conn:
        project = project_row(conn, project_id)
        epics = conn.execute(
            """SELECT * FROM epics WHERE project_id = %s AND archived = %s
               ORDER BY CASE priority WHEN 'high' THEN 1 WHEN 'medium' THEN 2 ELSE 3 END, id""",
            (project_id, archived),
        ).fetchall()
        sprints = conn.execute(
            """SELECT s.id, s.name, s.state, count(sr.requirement_id) AS requirement_count
               FROM sprints s LEFT JOIN sprint_requirements sr ON sr.sprint_id = s.id
               WHERE s.project_id = %s GROUP BY s.id ORDER BY s.id DESC""", (project_id,)
        ).fetchall()
    return render_template("project.html", project=project, epics=epics, archived=archived,
                           sprints=sprints, sprint_states=STATES)


@bp.route("/new", methods=["GET", "POST"])
@bp.route("/<int:project_id>/edit", methods=["GET", "POST"])
def project_form(project_id=None):
    with connect() as conn:
        project = project_row(conn, project_id, for_write=True) if project_id is not None else None
        data, errors = project or {}, {}
        if request.method == "POST":
            data, errors = read_form(is_epic=False)
            if not errors:
                values = (data["name"], data["description"])
                if project is None:
                    project_id = conn.execute(
                        "INSERT INTO projects (name, description) VALUES (%s, %s) RETURNING id",
                        values,
                    ).fetchone()["id"]
                else:
                    conn.execute("UPDATE projects SET name=%s, description=%s WHERE id=%s",
                                 (*values, project_id))
                return redirect(url_for(".detail", project_id=project_id), code=303)
    return render_template("form.html", kind="project", project=project, editing=project is not None,
                           data=data, errors=errors), 422 if errors else 200


@bp.route("/<int:project_id>/epics/new", methods=["GET", "POST"])
@bp.route("/<int:project_id>/epics/<int:epic_id>/edit", methods=["GET", "POST"])
def epic_form(project_id, epic_id=None):
    with connect() as conn:
        project = project_row(conn, project_id, for_write=True)
        epic = epic_row(conn, project_id, epic_id) if epic_id is not None else None
        if epic and epic["archived"]:
            abort(409, "Arşivdeki epic değiştirilemez.")
        data, errors = epic or {"priority": "medium"}, {}
        if request.method == "POST":
            data, errors = read_form(is_epic=True)
            if not errors:
                values = (data["name"], data["description"], data["priority"], project_id)
                if epic is None:
                    conn.execute(
                        "INSERT INTO epics (name, description, priority, project_id) VALUES (%s,%s,%s,%s)",
                        values,
                    )
                else:
                    conn.execute(
                        "UPDATE epics SET name=%s, description=%s, priority=%s WHERE project_id=%s AND id=%s",
                        (*values, epic_id),
                    )
                return redirect(url_for(".detail", project_id=project_id), code=303)
    return render_template("form.html", kind="epic", project=project, editing=epic is not None,
                           epic_id=epic_id, data=data, errors=errors), 422 if errors else 200


@bp.post("/<int:project_id>/archive")
def archive_project(project_id):
    with connect() as conn:
        project_row(conn, project_id, for_write=True)
        conn.execute("UPDATE projects SET archived = true WHERE id = %s", (project_id,))
    return redirect(url_for(".index", view="archived"), code=303)


@bp.post("/<int:project_id>/epics/<int:epic_id>/archive")
def archive_epic(project_id, epic_id):
    with connect() as conn:
        project_row(conn, project_id, for_write=True)
        epic_row(conn, project_id, epic_id)
        conn.execute("UPDATE epics SET archived = true WHERE project_id = %s AND id = %s",
                     (project_id, epic_id))
    return redirect(url_for(".detail", project_id=project_id, view="archived"), code=303)


@bp.get("/<int:project_id>/epics/<int:epic_id>/requirements")
def requirements(project_id, epic_id):
    query = request.args.get("q", "").strip()
    if len(query) > 120 or "\x00" in query:
        abort(400, "Arama metni en fazla 120 karakter olabilir.")
    with connect() as conn:
        project = project_row(conn, project_id)
        epic = epic_row(conn, project_id, epic_id)
        sprints = available_sprints(conn, project_id)
        sprint = sprint_context(sprints)
        sprint_id = int(sprint) if sprint else None
        completed = is_completed(sprints, sprint)
        items = conn.execute(
            """WITH scoped AS (
                   SELECT r.id, COALESCE(snap.name, r.name) AS name,
                          COALESCE(snap.acceptance_criteria, r.acceptance_criteria) AS acceptance_criteria,
                          snap.epic_name
                   FROM requirements r LEFT JOIN sprint_requirements sr
                     ON sr.requirement_id = r.id AND sr.sprint_id = %s
                   LEFT JOIN sprint_snapshots snap USING (sprint_id, requirement_id)
                   WHERE r.epic_id = %s AND (%s::int IS NULL OR sr.requirement_id IS NOT NULL)
               )
               SELECT * FROM scoped
               WHERE strpos(lower(name || ' ' || acceptance_criteria), lower(%s)) > 0
               ORDER BY id""", (sprint_id, epic_id, sprint_id, query),
        ).fetchall()
        if completed and items:
            epic["name"] = items[0]["epic_name"]
        statuses = requirement_states(conn, [item["id"] for item in items], sprint_id=sprint)
    if request.args.get("format") == "statuses":
        return {"statuses": statuses}
    return render_template("requirements.html", project=project, epic=epic, items=items, query=query,
                           statuses=statuses, sprint=sprint, sprints=sprints, completed=completed)


@bp.route("/<int:project_id>/epics/<int:epic_id>/requirements/new", methods=["GET", "POST"])
@bp.route("/<int:project_id>/epics/<int:epic_id>/requirements/<int:req_id>/edit", methods=["GET", "POST"])
def requirement_form(project_id, epic_id, req_id=None):
    data, errors = {}, {}
    with connect() as conn:
        project = project_row(conn, project_id, for_write=request.method == "POST")
        epic = epic_row(conn, project_id, epic_id)
        sprints = available_sprints(conn, project_id, req_id)
        sprint = sprint_context(sprints)
        if is_completed(sprints, sprint):
            abort(409, "Tamamlanan sprintte gereksinim değiştirilemez.")
        if project["archived"] or epic["archived"]:
            abort(409, "Arşivdeki kayıtlarda gereksinimler değiştirilemez.")
        if req_id is not None:
            data = conn.execute(
                "SELECT name, acceptance_criteria FROM requirements WHERE id = %s AND epic_id = %s",
                (req_id, epic_id),
            ).fetchone()
            if data is None:
                abort(404)
        if request.method == "POST":
            name = request.form.get("name", "").strip()
            criteria = request.form.get("acceptance_criteria", "").strip()
            data = {"name": name, "acceptance_criteria": criteria}
            if not 1 <= len(name) <= 120 or "\x00" in name:
                errors["name"] = "1 ile 120 karakter arasında bir gereksinim gir."
            if not 1 <= len(criteria) <= 2000 or "\x00" in criteria:
                errors["acceptance_criteria"] = "1 ile 2000 karakter arasında bir kabul kriteri gir."
            if not errors:
                if req_id is None:
                    req_id = conn.execute(
                        "INSERT INTO requirements (epic_id, name, acceptance_criteria) VALUES (%s, %s, %s) RETURNING id",
                        (epic_id, name, criteria),
                    ).fetchone()["id"]
                else:
                    conn.execute(
                        "UPDATE requirements SET name = %s, acceptance_criteria = %s WHERE id = %s AND epic_id = %s",
                        (name, criteria, req_id, epic_id),
                    )
                return redirect(url_for(".requirements", project_id=project_id, epic_id=epic_id,
                                        sprint_id=sprint, _anchor=f"req-{req_id}"), code=303)
    return render_template("requirement_form.html", project=project, epic=epic, data=data,
                           editing=req_id is not None, sprint=sprint, errors=errors), 422 if errors else 200
