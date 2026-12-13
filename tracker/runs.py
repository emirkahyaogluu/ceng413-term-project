"""Record manual step results and display the history of a test case."""

from uuid import UUID, uuid4

from flask import Blueprint, abort, redirect, render_template, request, url_for

from tracker.i18n import tr
from tracker.db import connect
from tracker.results import OUTCOMES, combined_outcome, requirement_results, scope_params
from tracker.sprints import available_sprints, is_completed, sprint_context

bp = Blueprint("runs", __name__)


def save_run(conn, case, sprint_id, submission_id, results):
    """Return the saved run ID, or None if a reused form contains different data."""
    run = conn.execute(
        """INSERT INTO test_runs (case_id, case_version, case_name, sprint_id, submission_id, outcome)
           VALUES (%s, %s, %s, %s, %s, %s) ON CONFLICT (case_id, submission_id) DO NOTHING RETURNING id""",
        (case["id"], case["version"], case["name"], sprint_id, submission_id, combined_outcome(list(results.values()))),
    ).fetchone()
    if run:
        with conn.cursor() as cursor:
            cursor.executemany(
                "INSERT INTO step_results (run_id, step_id, outcome) VALUES (%s, %s, %s)",
                [(run["id"], step_id, result) for step_id, result in results.items()],
            )
        return run["id"]

    previous = conn.execute(
        """SELECT r.id, r.sprint_id, sr.step_id, sr.outcome
           FROM test_runs r JOIN step_results sr ON sr.run_id = r.id
           WHERE r.case_id = %s AND r.submission_id = %s""",
        (case["id"], submission_id),
    ).fetchall()
    if previous and previous[0]["sprint_id"] == sprint_id:
        if {row["step_id"]: row["outcome"] for row in previous} == results:
            return previous[0]["id"]
    return None


@bp.route("/<int:case_id>/runs", methods=["GET", "POST"])
def record(project_id, epic_id, req_id, case_id):
    writing = request.method == "POST"
    errors = []
    selected = {}
    submission_id = uuid4()
    conflict = False
    with connect() as conn:
        query = """SELECT c.id, c.name, c.version, c.archived AS case_archived,
                          p.archived OR e.archived OR c.archived AS archived
                   FROM test_cases c JOIN requirements r ON r.id = c.requirement_id
                   JOIN epics e ON e.id = r.epic_id JOIN projects p ON p.id = e.project_id
                   WHERE p.id = %s AND e.id = %s AND r.id = %s AND c.id = %s"""
        if writing:
            query += " FOR SHARE OF p, e, c"
        case = conn.execute(query, (project_id, epic_id, req_id, case_id)).fetchone()
        if case is None:
            abort(404)
        if writing and case["archived"]:
            abort(409, tr("Arşivdeki kayda test sonucu eklenemez."))
        if writing and request.form.get("case_version", "1") != str(case["version"]):
            abort(409, tr("Senaryo değişti. Güncel adımları açıp tekrar dene."))
        sprints = available_sprints(conn, project_id, req_id, case_id=case_id)
        # A suggested target for a new run must not narrow the general history.
        history_scope = sprint_context(sprints, project=(conn, project_id))
        completed = is_completed(sprints, history_scope)
        if writing and completed:
            abort(409, "Tamamlanan sprinte test sonucu eklenemez.")
        if completed:
            snapshot = requirement_results(conn, [req_id], sprint_id=history_scope)[req_id]
            frozen = next(item for item in snapshot["cases"] if item["id"] == case_id)
            case["name"], case["version"] = frozen["name"], frozen.get("version", 1)
        steps = conn.execute(
            """SELECT id, position, action, expected_result FROM test_steps
               WHERE case_id = %s AND case_version = %s ORDER BY position""", (case_id, case["version"])
        ).fetchall()
        sprint = history_scope
        if sprint is None:
            active = [str(s["id"]) for s in sprints if s["state"] == "active"]
            if len(active) == 1:
                sprint = active[0]
            elif not any(s["state"] != "completed" for s in sprints):
                sprint = ""
        if writing:
            try:
                submission_id = UUID(request.form.get("submission_id", ""))
            except ValueError:
                abort(400, tr("Sonuç formunu yeniden aç."))
            choices = request.form.getlist("sprint_id")
            sprint = choices[0] if len(choices) == 1 else None
            if is_completed(sprints, sprint):
                abort(409, "Tamamlanan sprinte test sonucu eklenemez.")
            if sprint != "" and sprint not in {str(s["id"]) for s in sprints}:
                sprint = None
                errors.append(tr("Geçerli bir sprint veya Sprint dışında seçeneğini seç."))
            selected = {step["id"]: request.form.get(f"result_{step['id']}") for step in steps}
            if not steps or any(value not in OUTCOMES for value in selected.values()):
                errors.append(tr("Her test adımı için bir sonuç seç."))
            if not errors:
                run_id = save_run(conn, case, int(sprint) if sprint else None, submission_id, selected)
                if run_id is not None:
                    return redirect(url_for(".record", **request.view_args,
                                            sprint_id=sprint,
                                            _anchor=f"run-{run_id}"), code=303)
                conflict = True
                submission_id = uuid4()
                errors.append(tr("Bu form daha önce farklı seçimlerle kaydedildi. Aşağıdaki seçimlerini kontrol edip yeni bir sonuç olarak kaydedebilirsin."))
        if writing:
            history_scope = sprint
        history = conn.execute(
            """SELECT r.id, r.recorded_at AT TIME ZONE 'Europe/Istanbul' AS recorded_at,
                      r.outcome, r.case_version, r.case_name, r.sprint_id, s.name AS sprint_name,
                      step.position, step.action, step.expected_result, res.outcome AS step_outcome
               FROM test_runs r LEFT JOIN sprints s ON s.id = r.sprint_id
               JOIN step_results res ON res.run_id = r.id JOIN test_steps step ON step.id = res.step_id
               WHERE r.case_id = %s AND (%s OR r.sprint_id IS NOT DISTINCT FROM %s::int)
               ORDER BY r.id DESC, step.position""", (case_id, *scope_params(history_scope))
        ).fetchall()
    runs = {}
    for row in history:
        runs.setdefault(row["id"], []).append(row)
    status = 422 if errors else 200
    latest = frozen["outcome"] if completed else next(
        (row["outcome"] for row in history if row["case_version"] == case["version"]), "not_run"
    )
    return render_template("runs.html", case=case, case_id=case_id, req_id=req_id, steps=steps, sprints=sprints,
                           sprint=sprint, selected=selected, submission_id=submission_id, outcomes=OUTCOMES,
                           runs=runs, history_scope=history_scope, errors=errors, completed=completed,
                           latest=latest,
                           project_id=project_id, epic_id=epic_id, conflict=conflict), 409 if conflict else status
