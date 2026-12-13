"""Step and case aggregation use the same precedence rules."""

import pytest

from tracker.results import REQUIREMENT_STATES, combined_outcome


@pytest.mark.parametrize(("values", "outcome", "state"), [
    ([], "not_run", "Test bekliyor"),
    (["not_run"], "not_run", "Test bekliyor"),
    (["passed", "not_run"], "not_run", "Test bekliyor"),
    (["passed", "passed"], "passed", "Doğrulandı"),
    (["failed", "passed"], "failed", "Başarısız"),
    (["not_run", "failed"], "failed", "Başarısız"),
])
def test_automatic_status(values, outcome, state):
    assert combined_outcome(values) == outcome
    assert REQUIREMENT_STATES[outcome] == state


def test_dashboard_rates_separate_coverage_execution_and_success():
    from tracker.dashboard import summarize

    results = {
        1: {"outcome": "passed", "cases": [{"outcome": "passed"}]},
        2: {"outcome": "failed", "cases": [{"outcome": "failed"}, {"outcome": "not_run"}]},
        3: {"outcome": "not_run", "cases": []},
    }
    stats = summarize(results)
    assert stats["total"] == 3 and stats["progress"] == 33
    assert stats["covered"] == 2 and stats["coverage"] == 66
    assert stats["executed"] == 2 and stats["case_count"] == 3
    assert stats["success"] == 50 and stats["cases"]["not_run"] == 1
