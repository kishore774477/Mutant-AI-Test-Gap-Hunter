import pytest

from mutant.mutation_engine import (
    KNOWN_EQUIVALENT_MUTANTS,
    check_baseline,
    mutation_score,
    run_mutation_testing,
)


@pytest.fixture(scope="module")
def baseline_results():
    return run_mutation_testing()


def test_baseline_passes():
    assert check_baseline() is True


def test_many_mutants_generated(baseline_results):
    assert len(baseline_results) > 10


def test_some_mutants_survive_the_incomplete_suite(baseline_results):
    assert any(r.survived for r in baseline_results)


def test_known_equivalents_are_among_the_survivors(baseline_results):
    survived_keys = {(r.lineno, r.operator) for r in baseline_results if r.survived}
    for key in KNOWN_EQUIVALENT_MUTANTS:
        assert key in survived_keys


def test_mutation_score_is_a_percentage(baseline_results):
    assert 0.0 <= mutation_score(baseline_results) <= 100.0


def test_mutation_score_of_empty_list_is_zero():
    assert mutation_score([]) == 0.0


def test_mutation_score_matches_survived_count(baseline_results):
    killed = sum(1 for r in baseline_results if not r.survived)
    expected = round(100 * killed / len(baseline_results), 1)
    assert mutation_score(baseline_results) == expected


def test_a_targeted_extra_test_kills_more_mutants(baseline_results):
    extra = {
        "test_extra.py": (
            "from target import clamp\n\n"
            "def test_extra_clamp_below_range():\n"
            "    assert clamp(-5, 0, 10) == 0\n"
        )
    }
    with_extra = run_mutation_testing(extra_tests=extra)
    assert mutation_score(with_extra) >= mutation_score(baseline_results)
