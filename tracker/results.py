"""Summarize case and requirement outcomes using the latest applicable runs."""

from psycopg.types.json import Jsonb

OUTCOMES = {"passed": "Geçti", "failed": "Kaldı", "not_run": "Çalıştırılmadı"}
REQUIREMENT_STATES = {"passed": "Doğrulandı", "failed": "Başarısız", "not_run": "Test bekliyor"}


def combined_outcome(outcomes):
    if "failed" in outcomes:
        return "failed"
    if outcomes and all(result == "passed" for result in outcomes):
        return "passed"
    return "not_run"


def scope_params(sprint_id):
    """None includes all runs, '' matches only SQL NULL, an ID matches one sprint."""
    return sprint_id is None, int(sprint_id) if sprint_id else None


def latest_cases(conn, requirement_ids, *, sprint_id=None):
    return conn.execute(
        """SELECT c.id, c.name, c.requirement_id, COALESCE(latest.outcome, 'not_run') AS outcome
           FROM test_cases c
           LEFT JOIN LATERAL (
               SELECT r.outcome FROM test_runs r
               WHERE r.case_id = c.id AND (%s OR r.sprint_id IS NOT DISTINCT FROM %s::int)
               ORDER BY r.id DESC LIMIT 1
           ) latest ON true
           WHERE c.requirement_id = ANY(%s::int[]) ORDER BY c.id""",
        (*scope_params(sprint_id), requirement_ids),
    ).fetchall()


def requirement_results(conn, requirement_ids, *, sprint_id=None):
    """Group the latest cases once, including requirements without tests."""
    by_requirement = {req_id: [] for req_id in requirement_ids}
    frozen = {}
    if sprint_id and requirement_ids:
        rows = conn.execute(
            """SELECT requirement_id, cases FROM sprint_snapshots
               WHERE sprint_id = %s AND requirement_id = ANY(%s::int[])""",
            (int(sprint_id), requirement_ids),
        )
        frozen = {row["requirement_id"]: row["cases"] for row in rows}
        by_requirement.update(frozen)
    current = [req_id for req_id in requirement_ids if req_id not in frozen]
    if current:
        for row in latest_cases(conn, current, sprint_id=sprint_id):
            by_requirement[row["requirement_id"]].append(row)
    return {
        req_id: {"cases": cases, "outcome": combined_outcome([case["outcome"] for case in cases])}
        for req_id, cases in by_requirement.items()
    }


def requirement_states(conn, requirement_ids, *, sprint_id=None):
    results = requirement_results(conn, requirement_ids, sprint_id=sprint_id)
    return {req_id: REQUIREMENT_STATES[result["outcome"]] for req_id, result in results.items()}


def snapshot_sprint(conn, sprint_id):
    """Capture the final membership and latest scoped cases in the closing transaction."""
    items = conn.execute(
        """SELECT r.id, r.name, r.acceptance_criteria, e.name AS epic_name
           FROM sprint_requirements sr JOIN requirements r ON r.id = sr.requirement_id
           JOIN epics e ON e.id = r.epic_id
           WHERE sr.sprint_id = %s""", (sprint_id,)
    ).fetchall()
    if not items:
        return
    results = requirement_results(conn, [r["id"] for r in items], sprint_id=sprint_id)
    with conn.cursor() as cursor:
        cursor.executemany(
            """INSERT INTO sprint_snapshots
               (sprint_id, requirement_id, name, acceptance_criteria, epic_name, cases)
               VALUES (%s, %s, %s, %s, %s, %s)
               ON CONFLICT (sprint_id, requirement_id) DO NOTHING""",
            [(sprint_id, r["id"], r["name"], r["acceptance_criteria"], r["epic_name"],
              Jsonb(results[r["id"]]["cases"])) for r in items],
        )
