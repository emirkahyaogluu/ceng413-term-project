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


def percentage(part, total):
    return 100 * part // total if total else 0


def results_by_scope(conn, groups):
    """Batch {scope: requirement IDs} for one page without querying each sprint separately."""
    results = {scope: {} for scope in groups}
    pairs = [(scope, req_id) for scope, ids in groups.items() for req_id in ids]
    if not pairs:
        return results
    # Ordinality maps each returned row to its input pair, including the two
    # distinct NULL scopes (all runs and only out-of-sprint runs).
    params = [scope_params(scope) for scope, _ in pairs]
    rows = conn.execute(
        """SELECT w.pos, snap.cases, c.id, c.name, c.version, COALESCE(latest.outcome, 'not_run') AS outcome
           FROM unnest(%s::int[], %s::int[], %s::boolean[]) WITH ORDINALITY
                AS w(requirement_id, sprint_id, all_runs, pos)
           LEFT JOIN sprint_snapshots snap USING (sprint_id, requirement_id)
           LEFT JOIN test_cases c ON c.requirement_id = w.requirement_id AND NOT c.archived AND snap.sprint_id IS NULL
           LEFT JOIN LATERAL (
               SELECT r.outcome FROM test_runs r
               WHERE r.case_id = c.id AND r.case_version = c.version
                 AND (w.all_runs OR r.sprint_id IS NOT DISTINCT FROM w.sprint_id)
               ORDER BY r.id DESC LIMIT 1
           ) latest ON true
           ORDER BY w.pos, c.id""",
        ([req_id for _, req_id in pairs], [sprint for _, sprint in params], [all_runs for all_runs, _ in params]),
    )
    for row in rows:
        scope, req_id = pairs[row["pos"] - 1]
        cases = results[scope].setdefault(req_id, {"cases": row["cases"] or []})["cases"]
        if row["id"] is not None:
            cases.append({"id": row["id"], "name": row["name"], "version": row["version"],
                          "requirement_id": req_id, "outcome": row["outcome"]})
    for group in results.values():
        for result in group.values():
            result["outcome"] = combined_outcome([case["outcome"] for case in result["cases"]])
    return results


def requirement_results(conn, requirement_ids, *, sprint_id=None):
    return results_by_scope(conn, {sprint_id: requirement_ids})[sprint_id]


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
