import pytest

from mutant.evaluate import _classify_survivor, hunt_and_fill, sweep
from mutant.mutation_engine import KNOWN_EQUIVALENT_MUTANTS


@pytest.fixture(scope="module")
def hunt_result():
    return hunt_and_fill(use_llm=False)


def test_after_score_is_at_least_before_score(hunt_result):
    assert hunt_result["after_score"] >= hunt_result["before_score"]


def test_survivors_never_increase(hunt_result):
    assert hunt_result["survivors_after"] <= hunt_result["survivors_before"]


def test_equivalent_mutants_are_classified_separately(hunt_result):
    assert len(hunt_result["equivalent_mutant_ids"]) == len(KNOWN_EQUIVALENT_MUTANTS)
    assert set(hunt_result["equivalent_mutant_ids"]).isdisjoint(hunt_result["genuine_gap_mutant_ids"])


def test_fallback_coverage_is_bounded_to_known_functions(hunt_result):
    assert set(hunt_result["covered_by_fallback"]) <= {"classify_age", "grade_from_score", "clamp"}
    assert set(hunt_result["uncovered_by_fallback"]) <= {"is_valid_password", "max_of_three"}


def test_clamp_is_always_covered_since_its_survivors_are_unkillable(hunt_result):
    assert "clamp" in hunt_result["covered_by_fallback"]


def test_llm_is_not_attempted_when_disabled(hunt_result):
    assert hunt_result["llm_attempted"] is False
    assert hunt_result["llm_attempts"] == []


def test_newly_killed_were_previously_surviving(hunt_result):
    before_survivors = {r.mutant_id for r in hunt_result["before_results"] if r.survived}
    assert set(hunt_result["newly_killed_mutant_ids"]) <= before_survivors


def test_classify_survivor_equivalent_vs_gap():
    class Result:
        pass

    equivalent = Result()
    equivalent.lineno, equivalent.operator = next(iter(KNOWN_EQUIVALENT_MUTANTS))
    assert _classify_survivor(equivalent) == "equivalent"

    gap = Result()
    gap.lineno, gap.operator = 9999, "comparison"
    assert _classify_survivor(gap) == "gap"


def test_sweep_without_qwen_key_omits_llm_fields(monkeypatch):
    monkeypatch.delenv("QWEN_API_KEY", raising=False)
    result = sweep()
    assert "with_llm_after_score" not in result
    assert result["total_mutants"] > 0
    assert result["fallback_only_after_score"] >= result["before_score"]
