"""Plan a project's sprints and their requirement membership."""

from flask import Blueprint, abort, redirect, render_template, request, url_for

from tracker.db import connect, project_row
from tracker.results import requirement_states

bp = Blueprint("sprints", __name__, url_prefix="/<int:project_id>/sprints")
STATES = {"planned": "Planlandı", "active": "Aktif", "completed": "Tamamlandı"}


@bp.route("/new", methods=["GET", "POST"])
@bp.route("/<int:sprint_id>", methods=["GET", "POST"])
def plan(project_id, sprint_id=None):
    writing = request.method == "POST"
    errors = []
    with connect() as conn:
        project = project_row(conn, project_id, for_write=writing)
        if project["archived"] and sprint_id is None:
            abort(409, "Arşivdeki projeye sprint eklenemez.")
        data = {"name": "", "state": "planned"}
        if sprint_id is not None:
            data = conn.execute(
                "SELECT name, state, version FROM sprints WHERE id = %s AND project_id = %s",
                (sprint_id, project_id),
            ).fetchone()
            if data is None:
                abort(404)

        choices = conn.execute(
            """SELECT r.id, r.name, e.id AS epic_id, e.name AS epic_name, e.archived,
                      sr.requirement_id IS NOT NULL AS assigned
               FROM requirements r JOIN epics e ON e.id = r.epic_id
               LEFT JOIN sprint_requirements sr ON sr.requirement_id = r.id AND sr.sprint_id = %s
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
                errors.append("Sprint adı 1 ile 120 karakter arasında olmalı.")
            if data["state"] not in STATES:
                errors.append("Listeden bir sprint durumu seç.")
            if not selected.issubset(str(row["id"]) for row in choices):
                errors.append("Gereksinim seçimini güncel listeden tekrar yap.")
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
                return redirect(url_for("projects.detail", project_id=project_id,
                                        _anchor=f"sprint-{sprint_id}"), code=303)
        assigned_ids = [row["id"] for row in choices if row["assigned"]]
        statuses = requirement_states(conn, assigned_ids, sprint_id=sprint_id) if assigned_ids else {}
    if sprint_id is not None and not writing and request.args.get("format") == "statuses":
        return {"statuses": statuses}
    return render_template("sprint_form.html", project=project, sprint_id=sprint_id, data=data, statuses=statuses,
                           choices=choices, selected=selected, states=STATES, errors=errors), 422 if errors else 200
