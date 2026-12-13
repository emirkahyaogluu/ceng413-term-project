"""Record manual step results and display the history of a test case."""

from uuid import UUID, uuid4

from flask import Blueprint, abort, redirect, render_template, request, url_for

from tracker.db import connect
from tracker.results import OUTCOMES, RUN_OUTCOMES, combined_outcome

bp = Blueprint("runs", __name__)


def save_run(conn, case_id, sprint_id, submission_id, results):
    """Return the saved run ID, or None if a reused form contains different data."""
    run = conn.execute(
        """INSERT INTO test_runs (case_id, sprint_id, submission_id, outcome)
           VALUES (%s, %s, %s, %s) ON CONFLICT (case_id, submission_id) DO NOTHING RETURNING id""",
        (case_id, sprint_id, submission_id, combined_outcome(list(results.values()))),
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
        (case_id, submission_id),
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
        query = """SELECT c.name, p.archived OR e.archived AS archived
                   FROM test_cases c JOIN requirements r ON r.id = c.requirement_id
                   JOIN epics e ON e.id = r.epic_id JOIN projects p ON p.id = e.project_id
                   WHERE p.id = %s AND e.id = %s AND r.id = %s AND c.id = %s"""
        if writing:
            query += " FOR SHARE OF p, e"
        case = conn.execute(query, (project_id, epic_id, req_id, case_id)).fetchone()
        if case is None:
            abort(404)
        if writing and case["archived"]:
            abort(409, "Arşivdeki kayda test sonucu eklenemez.")
        steps = conn.execute(
            "SELECT id, position, action, expected_result FROM test_steps WHERE case_id = %s ORDER BY position",
            (case_id,),
        ).fetchall()
        sprints = conn.execute(
            """SELECT s.id, s.name, s.state FROM sprints s JOIN sprint_requirements sr ON sr.sprint_id = s.id
               WHERE sr.requirement_id = %s AND s.project_id = %s ORDER BY s.id""", (req_id, project_id)
        ).fetchall()
        sprint_ids = {str(s["id"]) for s in sprints}
        source_sprint = request.args.get("sprint_id")
        if writing:
            try:
                submission_id = UUID(request.form.get("submission_id", ""))
            except ValueError:
                abort(400, "Sonuç formunu yeniden aç.")
            sprint = request.form.get("sprint_id", "")
            if sprint and sprint not in sprint_ids:
                errors.append("Gereksinimin dahil olduğu bir sprint seç.")
            selected = {step["id"]: request.form.get(f"result_{step['id']}") for step in steps}
            if not steps or any(value not in OUTCOMES for value in selected.values()):
                errors.append("Her test adımı için bir sonuç seç.")
            if not errors:
                run_id = save_run(conn, case_id, int(sprint) if sprint else None, submission_id, selected)
                if run_id is not None:
                    return redirect(url_for(".record", **request.view_args,
                                            sprint_id=source_sprint if source_sprint in sprint_ids else None,
                                            _anchor=f"run-{run_id}"), code=303)
                conflict = True
                submission_id = uuid4()
                errors.append("Bu form daha önce farklı seçimlerle kaydedildi. Aşağıdaki seçimlerini kontrol edip yeni bir sonuç olarak kaydedebilirsin.")
        elif source_sprint is not None:
            if source_sprint not in sprint_ids:
                abort(404, "Bu gereksinim belirtilen sprintte bulunmuyor.")
            sprint = source_sprint
        else:
            active = [str(s["id"]) for s in sprints if s["state"] == "active"]
            sprint = active[0] if len(active) == 1 else ""
        history = conn.execute(
            """SELECT r.id, r.recorded_at AT TIME ZONE 'Europe/Istanbul' AS recorded_at,
                      r.outcome, s.name AS sprint_name, step.position, step.action, res.outcome AS step_outcome
               FROM test_runs r LEFT JOIN sprints s ON s.id = r.sprint_id
               JOIN step_results res ON res.run_id = r.id JOIN test_steps step ON step.id = res.step_id
               WHERE r.case_id = %s ORDER BY r.id DESC, step.position""", (case_id,)
        ).fetchall()
    runs = {}
    for row in history:
        runs.setdefault(row["id"], []).append(row)
    status = 422 if errors else 200
    return render_template("runs.html", case=case, case_id=case_id, req_id=req_id, steps=steps, sprints=sprints,
                           sprint=sprint, selected=selected, submission_id=submission_id, outcomes=OUTCOMES,
                           runs=runs, run_outcomes=RUN_OUTCOMES, errors=errors,
                           project_id=project_id, epic_id=epic_id, conflict=conflict), 409 if conflict else status
