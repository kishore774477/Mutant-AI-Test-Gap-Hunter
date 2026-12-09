"""Runs the (real) test suite against each (real) mutant in an isolated
temp directory, via a subprocess `pytest` call -- the same
never-exec()-in-process pattern used in Specwright (Day 22). A mutant
"survives" if every test passes against it (the suite didn't notice
anything changed); it's "killed" if at least one test fails or errors.
A timeout also counts as killed -- a test suite that hangs on bad input
is itself informative, not something to silently ignore.
"""
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

from .mutator import generate_mutants

PACKAGE_DIR = Path(__file__).resolve().parent
TARGET_SOURCE = (PACKAGE_DIR / "target.py").read_text(encoding="utf-8")
EXISTING_TESTS_SOURCE = (PACKAGE_DIR / "existing_tests.py").read_text(encoding="utf-8")

TEST_TIMEOUT_SECONDS = 30

# clamp()'s two comparison mutants (value < low -> <=, value > high -> >=)
# are genuine EQUIVALENT MUTANTS: for every (value, low, high), the branch
# that executes under the mutation returns the exact same output as the
# original, because at the only input where the two branches disagree on
# WHICH code path runs (value == low, or value == high), both paths return
# the same numeric value anyway. Verified by exhaustive brute force over
# value/low/high in [-5, 20] (see the project's dev history) -- not every
# mutant is a real test gap, and pretending otherwise would misrepresent
# what mutation testing actually found. See README.
KNOWN_EQUIVALENT_MUTANTS = {
    (18, "comparison"): "value<low vs value<=low: both branches return the same value when value==low.",
    (20, "comparison"): "value>high vs value>=high: both branches return the same value when value==high.",
}


@dataclass
class MutantResult:
    mutant_id: str
    operator: str
    description: str
    lineno: int
    mutated_source: str
    survived: bool


def _tests_all_pass(target_source: str, extra_tests: dict, tmpdir: Path) -> bool:
    (tmpdir / "target.py").write_text(target_source, encoding="utf-8")
    (tmpdir / "test_existing.py").write_text(EXISTING_TESTS_SOURCE, encoding="utf-8")
    for name, src in (extra_tests or {}).items():
        (tmpdir / name).write_text(src, encoding="utf-8")

    report = tmpdir / "report.xml"
    try:
        subprocess.run(
            [sys.executable, "-m", "pytest", str(tmpdir), "-q", f"--junitxml={report}"],
            cwd=str(tmpdir), capture_output=True, timeout=TEST_TIMEOUT_SECONDS, text=True,
        )
    except subprocess.TimeoutExpired:
        return False  # a hang counts as a kill: the suite caught something
    if not report.exists():
        return False

    root = ET.parse(report).getroot()
    failures = errors = 0
    for suite in root.iter("testsuite"):
        failures += int(suite.get("failures", 0))
        errors += int(suite.get("errors", 0))
    return (failures + errors) == 0


def check_baseline() -> bool:
    """Confirms the UN-mutated target passes its own existing tests --
    if this is ever False, mutation testing results are meaningless."""
    with tempfile.TemporaryDirectory(prefix="mutant_baseline_") as tmp:
        return _tests_all_pass(TARGET_SOURCE, {}, Path(tmp))


def run_mutation_testing(extra_tests: dict = None) -> list:
    mutants = generate_mutants(TARGET_SOURCE)
    results = []
    for m in mutants:
        with tempfile.TemporaryDirectory(prefix="mutant_") as tmp:
            survived = _tests_all_pass(m.mutated_source, extra_tests, Path(tmp))
        results.append(MutantResult(
            mutant_id=m.mutant_id, operator=m.operator, description=m.description,
            lineno=m.lineno, mutated_source=m.mutated_source, survived=survived,
        ))
    return results


def mutation_score(results: list) -> float:
    if not results:
        return 0.0
    killed = sum(1 for r in results if not r.survived)
    return round(100 * killed / len(results), 1)
