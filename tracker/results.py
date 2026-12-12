"""Summarize case and requirement outcomes using the latest applicable runs."""

OUTCOMES = {"passed": "Geçti", "failed": "Kaldı", "not_run": "Çalıştırılmadı"}
RUN_OUTCOMES = {**OUTCOMES, "not_run": "Sonuç bekliyor"}
REQUIREMENT_STATES = {"passed": "Doğrulandı", "failed": "Başarısız", "not_run": "Test bekliyor"}


def combined_outcome(outcomes):
    if "failed" in outcomes:
        return "failed"
    if outcomes and all(result == "passed" for result in outcomes):
        return "passed"
    return "not_run"


def requirement_states(conn, requirement_ids, *, sprint_id=None):
    results = conn.execute(
        """SELECT c.requirement_id, latest.outcome FROM test_cases c
           LEFT JOIN LATERAL (
               SELECT r.outcome FROM test_runs r
               WHERE r.case_id = c.id AND (%s::int IS NULL OR r.sprint_id = %s)
               ORDER BY r.id DESC LIMIT 1
           ) latest ON true
           WHERE c.requirement_id = ANY(%s::int[])""",
        (sprint_id, sprint_id, requirement_ids),
    ).fetchall()
    by_requirement = {req_id: [] for req_id in requirement_ids}
    for row in results:
        by_requirement[row["requirement_id"]].append(row["outcome"])
    return {req_id: REQUIREMENT_STATES[combined_outcome(outcomes)]
            for req_id, outcomes in by_requirement.items()}
