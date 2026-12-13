"""Plan a project's sprints and their requirement membership."""

from flask import Blueprint, abort, redirect, render_template, request, url_for

from tracker.i18n import tr
from tracker.db import connect, project_row
from tracker.results import (OUTCOMES, REQUIREMENT_STATES, percentage, requirement_results,
                             requirement_states, snapshot_sprint)

bp = Blueprint("sprints", __name__, url_prefix="/<int:project_id>/sprints")
STATES = {"planned": "Planlandı", "active": "Aktif", "completed": "Tamamlandı"}


def available_sprints(conn, project_id, req_id=None, *, case_id=None):
    return conn.execute(
        """SELECT s.id, s.name, s.state FROM sprints s
           WHERE s.project_id = %s AND (%s::int IS NULL OR EXISTS (
               SELECT 1 FROM sprint_requirements sr
               LEFT JOIN sprint_snapshots snap USING (sprint_id, requirement_id)
               WHERE sr.sprint_id = s.id AND sr.requirement_id = %s
                 AND (%s::int IS NULL OR snap.sprint_id IS NULL OR
                      snap.cases @> jsonb_build_array(jsonb_build_object('id', %s::int)))
           )) ORDER BY s.id""", (project_id, req_id, req_id, case_id, case_id)
    ).fetchall()


def sprint_context(sprints, *, project=None):
    values = request.args.getlist("sprint_id")
    if not values:
        return None
    if len(values) != 1:
        abort(400)
    sprint = values[0]
    if sprint and not any(str(item["id"]) == sprint for item in sprints):
        # On the run screen distinguish an unknown sprint from a stale membership.
        if project is not None:
            conn, project_id = project
            if not any(str(item["id"]) == sprint for item in available_sprints(conn, project_id)):
                abort(404, "Bu projede belirtilen sprint bulunmuyor.")
        abort(409, tr("Sprint seçimi artık geçerli değil. Sprint planını yeniden aç."))
    return sprint


def is_completed(sprints, sprint_id):
    return any(str(s["id"]) == sprint_id and s["state"] == "completed" for s in sprints)


@bp.get("/board")
def board(project_id):
    with connect() as conn:
        project = project_row(conn, project_id)
        sprints = available_sprints(conn, project_id)
        selected = sprint_context(sprints)
        if selected == "":
            abort(400, tr("Pano için bir sprint seç."))
        if not sprints:
            return render_template("board.html", project=project, sprint=None)
        if selected is None:
            # Pin the URL so a refresh cannot silently switch to another sprint.
            default = next((s for s in reversed(sprints) if s["state"] == "active"), sprints[-1])
            return redirect(url_for(".board", project_id=project_id, sprint_id=default["id"]))
        sprint = next(s for s in sprints if str(s["id"]) == selected)
        requirements = conn.execute(
            """SELECT r.id, COALESCE(snap.name, r.name) AS name, e.id AS epic_id,
                      COALESCE(snap.epic_name, e.name) AS epic_name, e.archived
               FROM sprint_requirements sr JOIN requirements r ON r.id = sr.requirement_id
               JOIN epics e ON e.id = r.epic_id
               LEFT JOIN sprint_snapshots snap USING (sprint_id, requirement_id)
               WHERE sr.sprint_id = %s AND e.project_id = %s
               ORDER BY e.id, r.id""", (sprint["id"], project_id)
        ).fetchall()
        results = requirement_results(conn, [r["id"] for r in requirements], sprint_id=sprint["id"])

    columns = {"not_run": [], "failed": [], "passed": []}
    for requirement in requirements:
        result = results[requirement["id"]]
        columns[result["outcome"]].append({**requirement, "cases": result["cases"]})
    total = len(requirements)
    verified = len(columns["passed"])
    progress = percentage(verified, total)
    return render_template("board.html", project=project, sprints=sprints, sprint=sprint, states=STATES,
                           columns=columns, labels=REQUIREMENT_STATES, outcomes=OUTCOMES,
                           total=total, verified=verified, progress=progress)


@bp.route("/new", methods=["GET", "POST"])
@bp.route("/<int:sprint_id>", methods=["GET", "POST"])
def plan(project_id, sprint_id=None):
    writing = request.method == "POST"
    errors = []
    with connect() as conn:
        project = project_row(conn, project_id, for_write=writing)
        if project["archived"] and sprint_id is None:
            abort(409, tr("Arşivdeki projeye sprint eklenemez."))
        data = {"name": "", "state": "planned"}
        if sprint_id is not None:
            data = conn.execute(
                "SELECT name, state, version FROM sprints WHERE id = %s AND project_id = %s",
                (sprint_id, project_id),
            ).fetchone()
            if data is None:
                abort(404)
            if writing and data["state"] == "completed":
                abort(409, tr("Tamamlanan sprint değiştirilemez."))

        read_only = project["archived"] or data["state"] == "completed"

        choices = conn.execute(
            """SELECT r.id, COALESCE(snap.name, r.name) AS name, e.id AS epic_id, e.name AS epic_name, e.archived,
                      sr.requirement_id IS NOT NULL AS assigned
               FROM requirements r JOIN epics e ON e.id = r.epic_id
               LEFT JOIN sprint_requirements sr ON sr.requirement_id = r.id AND sr.sprint_id = %s
               LEFT JOIN sprint_snapshots snap USING (sprint_id, requirement_id)
               WHERE e.project_id = %s AND (NOT e.archived OR sr.requirement_id IS NOT NULL)
               ORDER BY e.id, r.id""", (sprint_id, project_id)
        ).fetchall()
        selected = {str(row["id"]) for row in choices if row["assigned"]}
        if writing:
            if sprint_id is not None and request.form.get("version") != str(data["version"]):
                return render_template("sprint_conflict.html", project=project, sprint_id=sprint_id), 409
            data["name"] = request.form.get("name", "").strip()
            data["state"] = request.form.get("state", "")
            selected = set(request.form.getlist("requirement_id"))
            if not 1 <= len(data["name"]) <= 120 or "\x00" in data["name"]:
                errors.append(tr("Sprint adı 1 ile 120 karakter arasında olmalı."))
            if data["state"] not in STATES:
                errors.append(tr("Listeden bir sprint durumu seç."))
            if not selected.issubset(str(row["id"]) for row in choices):
                errors.append(tr("Gereksinim seçimini güncel listeden tekrar yap."))
            if not errors:
                if sprint_id is None:
                    sprint_id = conn.execute(
                        "INSERT INTO sprints (project_id, name, state) VALUES (%s, %s, %s) RETURNING id",
                        (project_id, data["name"], data["state"]),
                    ).fetchone()["id"]
                else:
                    conn.execute(
                        "UPDATE sprints SET name = %s, state = %s, version = version + 1 WHERE id = %s",
                        (data["name"], data["state"], sprint_id),
                    )
                selected_ids = [int(value) for value in selected]
                conn.execute(
                    "DELETE FROM sprint_requirements WHERE sprint_id = %s AND NOT (requirement_id = ANY(%s::int[]))",
                    (sprint_id, selected_ids),
                )
                conn.execute(
                    """INSERT INTO sprint_requirements (sprint_id, requirement_id)
                       SELECT %s, id FROM unnest(%s::int[]) AS selected(id) ON CONFLICT DO NOTHING""",
                    (sprint_id, selected_ids),
                )
                if data["state"] == "completed":
                    snapshot_sprint(conn, sprint_id)
                return redirect(url_for("projects.detail", project_id=project_id,
                                        _anchor=f"sprint-{sprint_id}"), code=303)
        assigned_ids = [row["id"] for row in choices if row["assigned"]]
        statuses = requirement_states(conn, assigned_ids, sprint_id=sprint_id) if assigned_ids else {}
    if sprint_id is not None and not writing and request.args.get("format") == "statuses":
        return {"statuses": statuses}
    return render_template("sprint_form.html", project=project, sprint_id=sprint_id, data=data, statuses=statuses,
                           read_only=read_only,
                           choices=choices, selected=selected, states=STATES, errors=errors), 422 if errors else 200
