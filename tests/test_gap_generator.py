from dataclasses import dataclass

from mutant.gap_generator import (
    enclosing_function_name,
    find_boundary_values,
    generate_fallback_tests,
    generate_llm_tests,
)


@dataclass
class FakeSurvivor:
    lineno: int


def test_enclosing_function_name():
    assert enclosing_function_name(9) == "classify_age"
    assert enclosing_function_name(41) == "grade_from_score"


def test_enclosing_function_name_outside_any_function():
    assert enclosing_function_name(1) is None


def test_find_boundary_values_classify_age():
    values = {b for _, _, b in find_boundary_values("classify_age")}
    assert values == {18, 65}


def test_find_boundary_values_grade_from_score():
    values = {b for _, _, b in find_boundary_values("grade_from_score")}
    assert values == {90, 80, 70, 60}


def test_find_boundary_values_ignores_non_name_left_side():
    # is_valid_password's `len(pw) < 8` has a Call on the left, not a Name
    assert find_boundary_values("is_valid_password") == []


def test_fallback_covers_generic_boundary_functions():
    survivors = [FakeSurvivor(lineno=9), FakeSurvivor(lineno=41)]
    tests, covered, uncovered = generate_fallback_tests(survivors)
    assert set(covered) == {"classify_age", "grade_from_score"}
    assert uncovered == []
    assert "from target import classify_age" in tests["test_gap_classify_age.py"]


def test_fallback_covers_clamp_as_a_special_case():
    tests, covered, uncovered = generate_fallback_tests([FakeSurvivor(lineno=18)])
    assert covered == ["clamp"]
    assert "from target import clamp" in tests["test_gap_clamp.py"]


def test_fallback_cannot_cover_password_or_tie_break_logic():
    survivors = [FakeSurvivor(lineno=26), FakeSurvivor(lineno=54)]
    tests, covered, uncovered = generate_fallback_tests(survivors)
    assert covered == []
    assert set(uncovered) == {"is_valid_password", "max_of_three"}


def test_generated_boundary_test_is_correct_by_construction():
    tests, _, _ = generate_fallback_tests([FakeSurvivor(lineno=9)])
    src = tests["test_gap_classify_age.py"]
    assert "classify_age(17) == 'minor'" in src
    assert "classify_age(18) == 'adult'" in src


def test_generate_llm_tests_without_api_key(monkeypatch):
    monkeypatch.delenv("QWEN_API_KEY", raising=False)
    code, error = generate_llm_tests("max_of_three", ["some mutation description"])
    assert code is None
    assert error == "QWEN_API_KEY not set"
