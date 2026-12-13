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
