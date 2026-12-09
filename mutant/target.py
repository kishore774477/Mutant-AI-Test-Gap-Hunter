"""The module under test. A small, deliberately realistic set of
functions with boundary conditions and operators -- exactly the kind of
code where a test suite that only checks "happy path" values leaves real
gaps that mutation testing (not just coverage) can find.
"""


def classify_age(age):
    if age < 18:
        return "minor"
    elif age < 65:
        return "adult"
    else:
        return "senior"


def clamp(value, low, high):
    if value < low:
        return low
    if value > high:
        return high
    return value


def is_valid_password(pw):
    if len(pw) < 8:
        return False
    has_digit = any(c.isdigit() for c in pw)
    has_alpha = any(c.isalpha() for c in pw)
    return has_digit and has_alpha


def discount_price(price, is_member):
    if is_member:
        return price * 0.9
    return price


def grade_from_score(score):
    if score >= 90:
        return "A"
    elif score >= 80:
        return "B"
    elif score >= 70:
        return "C"
    elif score >= 60:
        return "D"
    else:
        return "F"


def max_of_three(a, b, c):
    result = a
    if b > result:
        result = b
    if c > result:
        result = c
    return result
