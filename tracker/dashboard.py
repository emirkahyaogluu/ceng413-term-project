"""Read-only project statistics based on the same results as the sprint board."""

from collections import Counter
from datetime import timedelta

from flask import Blueprint, render_template

from tracker.db import connect, project_row
from tracker.results import OUTCOMES, REQUIREMENT_STATES, percentage, results_by_scope, scope_params
from tracker.sprints import STATES, available_sprints, sprint_context

bp = Blueprint("dashboard", __name__)


def summarize(results):
    requirements = Counter(item["outcome"] for item in results.values())
    cases = Counter(case["outcome"] for item in results.values() for case in item["cases"])
    covered = sum(bool(item["cases"]) for item in results.values())
    executed = cases["passed"] + cases["failed"]
    total = len(results)
    return dict(requirements=requirements, cases=cases, total=total, case_count=sum(cases.values()),
                covered=covered, executed=executed, progress=percentage(requirements["passed"], total),
                coverage=percentage(covered, total), success=percentage(cases["passed"], executed))


def activity(conn, project_id, scope):
    """Seven calendar days ending on the latest run in the selected scope."""
    rows = conn.execute(
        """SELECT (tr.recorded_at AT TIME ZONE 'Europe/Istanbul')::date AS day, count(*) AS runs
           FROM test_runs tr JOIN test_cases c ON c.id = tr.case_id
           JOIN requirements r ON r.id = c.requirement_id JOIN epics e ON e.id = r.epic_id
           WHERE e.project_id = %s AND (%s OR tr.sprint_id IS NOT DISTINCT FROM %s::int)
           GROUP BY day ORDER BY day DESC LIMIT 7""", (project_id, *scope_params(scope))
    ).fetchall()
    if not rows:
        return []
    counts = {row["day"]: row["runs"] for row in rows}
    start = rows[0]["day"] - timedelta(days=6)
    return [{"date": day, "runs": counts.get(day, 0)}
            for day in (start + timedelta(days=i) for i in range(7))]


@bp.get("/<int:project_id>/dashboard")
def index(project_id):
    with connect() as conn:
        project = project_row(conn, project_id)
        sprints = available_sprints(conn, project_id)
        scope = sprint_context(sprints)
        selected = next((s for s in sprints if str(s["id"]) == scope), None)
        groups = {str(s["id"]): [] for s in sprints}
        if not selected:
            groups[scope] = []
        items = conn.execute(
            """SELECT r.id, r.epic_id, r.name, sr.sprint_id, snap.name AS frozen_name
               FROM requirements r JOIN epics e ON e.id = r.epic_id
               LEFT JOIN sprint_requirements sr ON sr.requirement_id = r.id
               LEFT JOIN sprint_snapshots snap USING (sprint_id, requirement_id)
               WHERE e.project_id = %s ORDER BY r.id""", (project_id,)
        )
        visible = {}
        for item in items:
            key = str(item["sprint_id"])
            if key in groups and item["sprint_id"] is not None:
                groups[key].append(item["id"])
            if not selected or key == scope:
                visible[item["id"]] = dict(id=item["id"], epic_id=item["epic_id"],
                                           name=(item["frozen_name"] if selected else None) or item["name"])
        if not selected:
            groups[scope] = list(visible)
        results = results_by_scope(conn, groups)
        days = activity(conn, project_id, scope)

    for sprint in sprints:
        group = results[str(sprint["id"])]
        verified = sum(row["outcome"] == "passed" for row in group.values())
        sprint.update(verified=verified, total=len(group), progress=percentage(verified, len(group)))
    current = results[scope]
    gaps = [visible[key] for key, result in current.items() if not result["cases"]]
    failed = [visible[key] for key, result in current.items() if result["outcome"] == "failed"]
    return render_template("dashboard.html", project=project, selected=selected, scope=scope,
                           stats=summarize(current), days=days, sprints=sprints, states=STATES,
                           labels=REQUIREMENT_STATES, outcomes=OUTCOMES, gaps=gaps, failed=failed)
