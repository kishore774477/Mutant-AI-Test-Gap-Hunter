"""The bundled 'existing' test suite -- deliberately incomplete, the way
real test suites actually are: one happy-path assertion per function,
missing boundaries and missing branches. This is the suite mutation
testing is run against to find out what it's NOT catching. It is not a
strawman with zero tests; every function has at least one real,
passing test -- the gaps are the kind a reviewer would plausibly miss,
not an empty file.
"""
from target import classify_age, clamp, discount_price, grade_from_score, is_valid_password, max_of_three


def test_classify_age_minor():
    assert classify_age(10) == "minor"


def test_classify_age_senior():
    assert classify_age(70) == "senior"


def test_clamp_within_range():
    assert clamp(5, 0, 10) == 5


def test_is_valid_password_strong():
    assert is_valid_password("abc12345") is True


def test_is_valid_password_too_short():
    assert is_valid_password("a1") is False


def test_discount_price_member():
    assert discount_price(100, True) == 90.0


def test_grade_from_score_a():
    assert grade_from_score(95) == "A"


def test_grade_from_score_f():
    assert grade_from_score(50) == "F"


def test_max_of_three_c_is_largest():
    assert max_of_three(1, 2, 3) == 3
