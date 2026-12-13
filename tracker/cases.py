"""Manual test cases and their ordered steps, scoped to one requirement."""

from flask import Blueprint, abort, redirect, render_template, request, url_for

from tracker.i18n import tr
from tracker.db import connect
from tracker.runs import bp as runs_bp
from tracker.results import OUTCOMES, REQUIREMENT_STATES, requirement_results
from tracker.sprints import available_sprints, is_completed, sprint_context

bp = Blueprint(
    "cases", __name__,
    url_prefix="/<int:project_id>/epics/<int:epic_id>/requirements/<int:req_id>/tests",
)
bp.register_blueprint(runs_bp)


def renew_requirement_cases(conn, req_id):
    """Carry active steps forward without carrying results across a requirement change."""
    conn.execute(
        """WITH revised AS (
               UPDATE test_cases SET version = version + 1
               WHERE requirement_id = %s AND NOT archived
               RETURNING id, version
           )
           INSERT INTO test_steps (case_id, case_version, position, action, expected_result)
           SELECT c.id, c.version, s.position, s.action, s.expected_result
           FROM revised c JOIN test_steps s ON s.case_id = c.id AND s.case_version = c.version - 1
           ORDER BY c.id, s.position""",
        (req_id,),
    )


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
        archived = []
        if not completed:
            archived = conn.execute(
                """SELECT id, name, version FROM test_cases
                   WHERE requirement_id = %s AND archived ORDER BY id""", (req_id,)
            ).fetchall()
        # Snapshots made before versioning always refer to the original steps.
        displayed = cases + archived
        steps = conn.execute(
            """SELECT s.case_id, s.position, s.action, s.expected_result
               FROM test_steps s JOIN unnest(%s::int[], %s::int[]) AS wanted(id, version)
                 ON s.case_id = wanted.id AND s.case_version = wanted.version
               ORDER BY s.case_id, s.position""",
            ([c["id"] for c in displayed], [c.get("version", 1) for c in displayed]),
        ).fetchall()
    by_case = {}
    for step in steps:
        by_case.setdefault(step["case_id"], []).append(step)
    return render_template("cases.html", requirement=requirement, cases=cases, steps=by_case,
                           archived_cases=archived, outcomes=OUTCOMES,
                           sprint=sprint, sprints=sprints, status=status, completed=completed,
                           project_id=project_id, epic_id=epic_id)


def read_case_form():
    name = request.form.get("name", "").strip()
    actions = request.form.getlist("action")
    results = request.form.getlist("expected_result")
    steps = []
    errors = []
    if not 1 <= len(name) <= 120 or "\x00" in name:
        errors.append(tr("Senaryo adı 1 ile 120 karakter arasında olmalı."))
    if not actions and not results:
        errors.append(tr("En az bir test adımı ekle."))
    for index in range(max(len(actions), len(results))):
        action = actions[index].strip() if index < len(actions) else ""
        result = results[index].strip() if index < len(results) else ""
        steps.append({"action": action, "expected_result": result})
        if any(not 1 <= len(value) <= 1000 or "\x00" in value for value in (action, result)):
            errors.append(tr("{step}. adım için işlem ve beklenen sonucu 1–1000 karakterle yaz.").format(step=index + 1))
    return name, steps, errors


def writable_context(conn, project_id, epic_id, req_id):
    requirement = get_requirement(conn, project_id, epic_id, req_id, lock=request.method == "POST")
    sprints = available_sprints(conn, project_id, req_id)
    sprint = sprint_context(sprints)
    if is_completed(sprints, sprint) or requirement["archived"]:
        abort(409, tr("Arşivdeki kayıtlar ve tamamlanan sprintler salt okunur."))
    return requirement, sprint


def writable_case(conn, req_id, case_id, *, check_version):
    query = "SELECT id, name, version, archived FROM test_cases WHERE id = %s AND requirement_id = %s"
    if request.method == "POST":
        query += " FOR UPDATE"
    case = conn.execute(query, (case_id, req_id)).fetchone()
    if case is None:
        abort(404)
    if case["archived"]:
        abort(409, tr("Arşivdeki senaryo değiştirilemez."))
    if check_version and request.form.get("version") != str(case["version"]):
        abort(409, tr("Senaryo değişti. Güncel sürümü açıp tekrar dene."))
    return case


@bp.route("/new", methods=["GET", "POST"])
@bp.route("/<int:source_id>/copy", methods=["GET", "POST"])
@bp.route("/<int:case_id>/edit", methods=["GET", "POST"])
def form(project_id, epic_id, req_id, source_id=None, case_id=None):
    editing = case_id is not None
    writing = request.method == "POST"
    name, steps, errors, version = "", [], [], 1
    with connect() as conn:
        requirement, sprint = writable_context(conn, project_id, epic_id, req_id)
        if editing or source_id is not None:
            case = writable_case(conn, req_id, case_id if editing else source_id,
                                 check_version=editing and writing)
            name = case["name"]
            if editing:
                version = case["version"]
            steps = conn.execute(
                """SELECT action, expected_result FROM test_steps
                   WHERE case_id = %s AND case_version = %s ORDER BY position""",
                (case["id"], case["version"]),
            ).fetchall()
        if writing:
            original = name, steps
            name, steps, errors = read_case_form()
            if not errors:
                changed = original != (name, steps)
                if not editing:
                    case_id = conn.execute(
                        "INSERT INTO test_cases (requirement_id, name) VALUES (%s, %s) RETURNING id",
                        (req_id, name),
                    ).fetchone()["id"]
                elif changed:
                    version = conn.execute(
                        """UPDATE test_cases SET name = %s, version = version + 1
                           WHERE id = %s RETURNING version""", (name, case_id)
                    ).fetchone()["version"]
                if not editing or changed:
                    # Never replace steps referenced by previous runs or closed sprints.
                    with conn.cursor() as cur:
                        cur.executemany(
                            """INSERT INTO test_steps (case_id, case_version, position, action, expected_result)
                               VALUES (%s,%s,%s,%s,%s)""",
                            [(case_id, version, i, step["action"], step["expected_result"])
                             for i, step in enumerate(steps, 1)],
                        )
                return redirect(url_for(".index", project_id=project_id, epic_id=epic_id, req_id=req_id,
                                        sprint_id=sprint, _anchor=f"case-{case_id}"), code=303)
    return render_template("case_form.html", requirement=requirement, name=name, steps=steps or [{}],
                           errors=errors, copying=source_id is not None, editing=editing, case_id=case_id,
                           version=version, sprint=sprint, project_id=project_id, epic_id=epic_id), 422 if errors else 200


@bp.post("/<int:case_id>/archive")
def archive(project_id, epic_id, req_id, case_id):
    with connect() as conn:
        _, sprint = writable_context(conn, project_id, epic_id, req_id)
        writable_case(conn, req_id, case_id, check_version=True)
        conn.execute("UPDATE test_cases SET archived = true WHERE id = %s", (case_id,))
    return redirect(url_for(".index", project_id=project_id, epic_id=epic_id, req_id=req_id,
                            sprint_id=sprint, _anchor="archived-cases"), code=303)
