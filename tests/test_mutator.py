from mutant.mutation_engine import TARGET_SOURCE
from mutant.mutator import generate_mutants


def test_comparison_flip():
    mutants = generate_mutants("def f(x):\n    return x < 5\n")
    comparison = [m for m in mutants if m.operator == "comparison"]
    assert len(comparison) == 1
    assert "<=" in comparison[0].mutated_source
    assert "Changed `<` to `<=`" in comparison[0].description


def test_arithmetic_flip():
    mutants = generate_mutants("def f(x):\n    return x + 2\n")
    arithmetic = [m for m in mutants if m.operator == "arithmetic"]
    assert len(arithmetic) == 1
    assert " - " in arithmetic[0].mutated_source


def test_logical_flip():
    mutants = generate_mutants("def f(a, b):\n    return a and b\n")
    logical = [m for m in mutants if m.operator == "logical"]
    assert len(logical) == 1
    assert " or " in logical[0].mutated_source


def test_boolean_flip():
    mutants = generate_mutants("def f():\n    return True\n")
    assert len(mutants) == 1
    assert mutants[0].operator == "boolean"
    assert "False" in mutants[0].mutated_source


def test_constant_plus_minus_one():
    mutants = generate_mutants("def f():\n    return 5\n")
    ops = {m.operator: m.mutated_source for m in mutants}
    assert set(ops) == {"const_plus1", "const_minus1"}
    assert "return 6" in ops["const_plus1"]
    assert "return 4" in ops["const_minus1"]


def test_bool_constant_is_not_also_mutated_as_int():
    mutants = generate_mutants("def f():\n    return True\n")
    assert all(m.operator != "const_plus1" and m.operator != "const_minus1" for m in mutants)


def test_mutant_ids_are_sequential():
    mutants = generate_mutants("def f(x):\n    return x < 5 and x > 0\n")
    assert [m.mutant_id for m in mutants] == [f"M{i + 1}" for i in range(len(mutants))]


def test_no_candidates_means_no_mutants():
    assert generate_mutants("def f():\n    return 'hello'\n") == []


def test_target_module_has_many_mutants():
    mutants = generate_mutants(TARGET_SOURCE)
    assert len(mutants) > 10
    assert {m.operator for m in mutants} >= {"comparison", "boolean"}
