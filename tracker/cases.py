"""Manual test cases and their ordered steps, scoped to one requirement."""

from flask import Blueprint, abort, redirect, render_template, request, url_for

from tracker.db import connect
from tracker.runs import bp as runs_bp
from tracker.results import OUTCOMES, REQUIREMENT_STATES, requirement_results
from tracker.sprints import available_sprints, is_completed, sprint_context

bp = Blueprint(
    "cases", __name__,
    url_prefix="/<int:project_id>/epics/<int:epic_id>/requirements/<int:req_id>/tests",
)
bp.register_blueprint(runs_bp)


def get_requirement(conn, project_id, epic_id, req_id, *, lock=False):
    query = """SELECT r.id, r.name, r.acceptance_criteria, e.name AS epic_name,
                      (e.archived OR p.archived) AS archived
               FROM requirements r
               JOIN epics e ON r.epic_id = e.id
               JOIN projects p ON e.project_id = p.id
               WHERE p.id = %s AND e.id = %s AND r.id = %s"""
    if lock:
        query += " FOR SHARE OF p, e"
    requirement = conn.execute(query, (project_id, epic_id, req_id)).fetchone()
    if requirement is None:
        abort(404)
    return requirement


@bp.get("")
def index(project_id, epic_id, req_id):
    with connect() as conn:
        requirement = get_requirement(conn, project_id, epic_id, req_id)
        sprints = available_sprints(conn, project_id, req_id)
        sprint = sprint_context(sprints)
        completed = is_completed(sprints, sprint)
        if completed:
            snapshot = conn.execute(
                """SELECT name, acceptance_criteria, epic_name FROM sprint_snapshots
                   WHERE sprint_id = %s AND requirement_id = %s""", (int(sprint), req_id)
            ).fetchone()
            requirement.update(snapshot)
        result = requirement_results(conn, [req_id], sprint_id=sprint)[req_id]
        cases = result["cases"]
        status = REQUIREMENT_STATES[result["outcome"]]
        steps = conn.execute(
            """SELECT s.case_id, s.position, s.action, s.expected_result
               FROM test_steps s JOIN test_cases c ON c.id = s.case_id
               WHERE c.requirement_id = %s ORDER BY s.case_id, s.position""", (req_id,)
        ).fetchall()
    by_case = {}
    for step in steps:
        by_case.setdefault(step["case_id"], []).append(step)
    return render_template("cases.html", requirement=requirement, cases=cases, steps=by_case, outcomes=OUTCOMES,
                           sprint=sprint, sprints=sprints, status=status, completed=completed,
                           project_id=project_id, epic_id=epic_id)


def read_case_form():
    name = request.form.get("name", "").strip()
    actions = request.form.getlist("action")
    results = request.form.getlist("expected_result")
    steps = []
    errors = []
    if not 1 <= len(name) <= 120 or "\x00" in name:
        errors.append("Senaryo adı 1 ile 120 karakter arasında olmalı.")
    if not actions and not results:
        errors.append("En az bir test adımı ekle.")
    for index in range(max(len(actions), len(results))):
        action = actions[index].strip() if index < len(actions) else ""
        result = results[index].strip() if index < len(results) else ""
        steps.append({"action": action, "expected_result": result})
        if any(not 1 <= len(value) <= 1000 or "\x00" in value for value in (action, result)):
            errors.append(f"{index + 1}. adım için işlem ve beklenen sonucu 1–1000 karakterle yaz.")
    return name, steps, errors


@bp.route("/new", methods=["GET", "POST"])
@bp.route("/<int:source_id>/copy", methods=["GET", "POST"])
def form(project_id, epic_id, req_id, source_id=None):
    name, steps, errors = "", [], []
    with connect() as conn:
        requirement = get_requirement(conn, project_id, epic_id, req_id, lock=request.method == "POST")
        sprints = available_sprints(conn, project_id, req_id)
        sprint = sprint_context(sprints)
        if is_completed(sprints, sprint):
            abort(409, "Tamamlanan sprinte test senaryosu eklenemez.")
        if requirement["archived"]:
            abort(409, "Arşivdeki kayıtlara test senaryosu eklenemez.")
        if source_id is not None:
            source = conn.execute(
                "SELECT name FROM test_cases WHERE id = %s AND requirement_id = %s", (source_id, req_id)
            ).fetchone()
            if source is None:
                abort(404)
            if request.method == "GET":
                name = source["name"]
                steps = conn.execute(
                    "SELECT action, expected_result FROM test_steps WHERE case_id = %s ORDER BY position",
                    (source_id,),
                ).fetchall()
        if request.method == "POST":
            name, steps, errors = read_case_form()
            if not errors:
                case_id = conn.execute(
                    "INSERT INTO test_cases (requirement_id, name) VALUES (%s, %s) RETURNING id",
                    (req_id, name),
                ).fetchone()["id"]
                with conn.cursor() as cur:
                    cur.executemany(
                        "INSERT INTO test_steps (case_id, position, action, expected_result) VALUES (%s,%s,%s,%s)",
                        [(case_id, i, step["action"], step["expected_result"])
                         for i, step in enumerate(steps, 1)],
                    )
                return redirect(url_for(".index", project_id=project_id, epic_id=epic_id, req_id=req_id,
                                        sprint_id=sprint, _anchor=f"case-{case_id}"), code=303)
    return render_template("case_form.html", requirement=requirement, name=name, steps=steps or [{}],
                           errors=errors, copying=source_id is not None, sprint=sprint, project_id=project_id,
                           epic_id=epic_id), 422 if errors else 200
