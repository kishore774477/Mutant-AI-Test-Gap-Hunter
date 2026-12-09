"""Generates new tests aimed at killing surviving mutants, with the same
honest split as Specwright (Day 22): a mechanical fallback that handles
genuinely mechanical gaps (a numeric boundary on a direct function
parameter), and an optional real Qwen2.5-Coder-3B call for gaps that need
actual understanding of what the function does (a tie-breaking rule, a
compound boolean condition) -- the fallback does not pretend to handle
those, it reports them as uncovered.

Every fallback-generated boundary assertion is computed by calling the
REAL, un-mutated target function at runtime -- never a hand-guessed
expected value -- so the generated test is correct by construction.
"""
import ast
import json
import os
import re
import urllib.error
import urllib.request

from .mutation_engine import TARGET_SOURCE

QWEN_BASE_URL = "https://model.aiwiththiru.in"

# Functions whose surviving mutants are a numeric boundary directly on a
# function parameter -- mechanical enough for the fallback to handle by
# calling the real function at boundary-1/boundary/boundary+1.
GENERIC_BOUNDARY_FUNCTIONS = {"classify_age", "grade_from_score"}


def _load_target_namespace() -> dict:
    namespace = {}
    exec(compile(TARGET_SOURCE, "target.py", "exec"), namespace)
    return namespace


def enclosing_function_name(lineno: int):
    tree = ast.parse(TARGET_SOURCE)
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.lineno <= lineno <= (node.end_lineno or node.lineno):
            return node.name
    return None


def find_boundary_values(function_name: str) -> list:
    """(lineno, param_name, boundary_value) for every direct-parameter
    numeric-literal Compare inside the named function."""
    tree = ast.parse(TARGET_SOURCE)
    func = next((n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == function_name), None)
    if func is None:
        return []
    out = []
    for node in ast.walk(func):
        if isinstance(node, ast.Compare) and len(node.ops) == 1:
            left, comparator = node.left, node.comparators[0]
            if (isinstance(left, ast.Name) and isinstance(comparator, ast.Constant)
                    and isinstance(comparator.value, (int, float)) and not isinstance(comparator.value, bool)):
                out.append((node.lineno, left.id, comparator.value))
    return out


def _boundary_test_source(fn_name: str, boundary) -> str:
    ns = _load_target_namespace()
    fn = ns[fn_name]
    lo, at, hi = boundary - 1, boundary, boundary + 1
    v_lo, v_at, v_hi = fn(lo), fn(at), fn(hi)
    safe_boundary = str(boundary).replace("-", "neg").replace(".", "_")
    test_name = f"test_gap_{fn_name}_boundary_{safe_boundary}"
    return (
        f"from target import {fn_name}\n\n"
        f"def {test_name}():\n"
        f"    assert {fn_name}({lo!r}) == {v_lo!r}\n"
        f"    assert {fn_name}({at!r}) == {v_at!r}\n"
        f"    assert {fn_name}({hi!r}) == {v_hi!r}\n"
    )


def _clamp_tests() -> str:
    ns = _load_target_namespace()
    clamp = ns["clamp"]
    below = clamp(-5, 0, 10)
    above = clamp(15, 0, 10)
    return (
        "from target import clamp\n\n"
        "def test_gap_clamp_below_range():\n"
        f"    assert clamp(-5, 0, 10) == {below!r}\n\n"
        "def test_gap_clamp_above_range():\n"
        f"    assert clamp(15, 0, 10) == {above!r}\n"
    )


def generate_fallback_tests(survivors: list) -> dict:
    """Returns {filename: test_source} for functions the fallback can
    handle, plus the list of function names it could NOT handle."""
    functions = sorted({enclosing_function_name(m.lineno) for m in survivors} - {None})
    tests = {}
    covered, uncovered = [], []
    for fn_name in functions:
        if fn_name in GENERIC_BOUNDARY_FUNCTIONS:
            boundaries = find_boundary_values(fn_name)
            parts = [_boundary_test_source(fn_name, b) for _, _, b in {(ln, p, b) for ln, p, b in boundaries}]
            if parts:
                tests[f"test_gap_{fn_name}.py"] = "\n\n".join(parts)
                covered.append(fn_name)
            else:
                uncovered.append(fn_name)
        elif fn_name == "clamp":
            tests["test_gap_clamp.py"] = _clamp_tests()
            covered.append(fn_name)
        else:
            uncovered.append(fn_name)
    return tests, covered, uncovered


def _build_prompt(function_name: str, function_source: str, mutant_descriptions: list) -> str:
    descriptions = "\n".join(f"  - {d}" for d in mutant_descriptions)
    return (
        f"Here is a Python function:\n```python\n{function_source}\n```\n"
        f"The following deliberate mutations to this function were NOT caught by the existing test suite:\n"
        f"{descriptions}\n"
        f"Write ONE or more pytest test functions (named test_*) that call `{function_name}` with inputs "
        f"that would pass on the ORIGINAL function above but FAIL on each mutated version described. "
        f"Return ONLY the test code (including `from target import {function_name}`), no explanation."
    )


def _function_source(function_name: str) -> str:
    tree = ast.parse(TARGET_SOURCE)
    func = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == function_name)
    return ast.get_source_segment(TARGET_SOURCE, func)


def generate_llm_tests(function_name: str, mutant_descriptions: list, timeout: float = 20.0):
    """Returns (test_source_or_None, error_message_or_None). The response
    is validated with ast.parse and checked for at least one `test_`
    function before being accepted -- see Specwright (Day 22) for why."""
    api_key = os.environ.get("QWEN_API_KEY")
    if not api_key:
        return None, "QWEN_API_KEY not set"

    prompt = _build_prompt(function_name, _function_source(function_name), mutant_descriptions)
    payload = json.dumps({
        "prompt": prompt,
        "system": "You are Qwen, a precise Python testing assistant. Output only valid pytest code.",
        "max_tokens": 400, "temperature": 0.0,
    }).encode("utf-8")
    req = urllib.request.Request(
        f"{QWEN_BASE_URL}/generate", data=payload, method="POST",
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = json.loads(resp.read())
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        return None, f"Qwen endpoint unreachable: {e}"
    except Exception as e:
        return None, f"Qwen request failed: {e}"

    text = body.get("text", "")
    fence = re.search(r"```(?:python)?\s*\n(.*?)```", text, re.DOTALL)
    code = (fence.group(1) if fence else text).strip() + "\n"
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return None, "Qwen response was not valid Python"
    if not any(isinstance(n, ast.FunctionDef) and n.name.startswith("test_") for n in tree.body):
        return None, "Qwen response did not define a test_ function"
    return code, None
