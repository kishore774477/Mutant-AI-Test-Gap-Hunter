# Mutant — AI Test-Gap Hunter

**Day 23 of 30** — Week 4 (Next-Gen Software Engineering). Runs real mutation testing (AST operators
+ a subprocess `pytest` run per mutant) against a deliberately incomplete bundled test suite, finds
the mutants that survive, generates new tests that actually kill them, and re-verifies the mutation
score — rather than just reporting a "before" number and assuming the fix worked.

Open: http://127.0.0.1:8320 · API docs: http://127.0.0.1:8320/docs

## What makes it different

| | A typical "test coverage" tool | Mutant |
|---|---|---|
| What it measures | Line/branch coverage — did the test *execute* the code? | Mutation score — would the test *notice* if the code were wrong? |
| Mutants | Often a paid third-party library | Generated with Python's own `ast` module: comparison, arithmetic, logical, boolean and constant flips — no extra dependency |
| Verdict on a survivor | Reported as "coverage gap", full stop | Classified: a genuine test gap, or a provable *equivalent mutant* (unkillable by any input) — verified by brute force, not assumed |
| Fix | "Write more tests" (unspecified) | New tests generated and correct by construction (computed by calling the real, un-mutated function), then the mutation score is **re-measured**, not assumed to have improved |

## What you build (per the plan card)

- `mutant/target.py` — 6 small functions with real boundary conditions (age brackets, clamping,
  password validation, a member discount, a grading scale, a three-way max).
- `mutant/existing_tests.py` — a deliberately incomplete bundled suite: one happy-path test per
  function, missing the boundaries and branches a reviewer would plausibly miss.
- `mutant/mutator.py` — AST mutation operators (comparison/arithmetic/logical/boolean/±1-constant
  flips), reserialized with stdlib `ast.unparse`.
- `mutant/mutation_engine.py` — runs every mutant against the test suite in an isolated subprocess
  `pytest` call (never `exec()`'d in-process, same pattern as Specwright, Day 22) and computes the
  mutation score.
- `mutant/gap_generator.py` — two test-generation paths: a mechanical fallback for numeric boundaries
  on a direct function parameter, and an optional real Qwen2.5-Coder-3B call for gaps that need actual
  understanding of the function's logic.
- `mutant/evaluate.py` — the full hunt-and-fill pipeline, measuring the score before and *after*
  re-running mutation testing with the new tests added.

## The Qwen integration

This project optionally calls a real Qwen2.5-Coder-3B inference endpoint for surviving mutants the
mechanical fallback can't cover — a tie-breaking comparison, a compound boolean condition. Set
`QWEN_API_KEY` (see `.env.example`) to try it; with no key set, Mutant runs entirely on the mechanical
fallback. The response is validated with `ast.parse` and checked for an actual `test_`-prefixed
function before being accepted.

**Honest status as of this build:** the endpoint was unreachable when this project was built (connection
refused), so the LLM path is implemented and unit-tested (mocked, no network calls in the test suite)
but its real-world kill rate on `is_valid_password` and `max_of_three` was not measured this session.
The Coverage sweep tab reports this plainly instead of showing a number that was never measured.

## Quickstart

```powershell
start.bat
```
or
```powershell
cd "Mutant-AI-Test-Gap-Hunter"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python run.py
```

## Run the tests

```powershell
python -m pytest -q
```
Covers the mutation operators in isolation, the subprocess-based mutation engine (including that the
two known equivalent mutants always survive, by design), the boundary-value and fallback-coverage
logic, the before/after/sweep pipeline, and the API. Running mutation testing spawns one `pytest`
subprocess per mutant per pass, so the suite takes noticeably longer than a typical unit-test run —
that cost is the whole point: it's what makes the mutation score real rather than guessed.

## What this project found, including the parts that were less clean than hoped

- **Two of `clamp`'s mutants are genuine equivalent mutants — not a bug, a real and well-documented
  mutation-testing phenomenon.** Flipping `value < low` to `value <= low`, and `value > high` to
  `value >= high`, produces mutants that return the *exact same output* for every possible input: at
  the only point where the two code paths disagree about which branch runs (`value == low` or
  `value == high`), both branches return the same numeric value anyway. This was first suspected
  during development when generated tests for `clamp`'s boundaries didn't kill those two mutants no
  matter how they were written — verified by exhaustive brute force over a wide value/low/high range,
  not just assumed, before concluding they're unkillable by design. `mutation_engine.py`'s
  `KNOWN_EQUIVALENT_MUTANTS` documents the exact reasoning, and the dashboard tags these mutants
  **equivalent — unkillable** instead of lumping them in with genuine gaps.
- **The mechanical fallback deliberately does not attempt `is_valid_password` or `max_of_three`.**
  Both have survivors that are mechanically generatable in principle (a tie-break on `max_of_three`,
  for instance), but handling them would blur the honest line this project is trying to draw: the
  fallback computes boundary values by calling the real function directly on its parameters, and
  reaches for the real Qwen call the moment a gap requires reasoning about compound logic instead.
- **Every fallback-generated test is correct by construction, not hand-guessed.** `_boundary_test_source`
  and `_clamp_tests` call the real, un-mutated target function at runtime to get the expected value,
  rather than a human (or an LLM) writing down what they think the answer should be — a wrong guess
  would silently produce a test that fails against *correct* code.

## Limitations

- **Mutation operators cover 5 common categories, not every mutation-testing operator in the
  literature.** No statement-deletion mutants, no return-value mutants, no exception-handling mutants.
- **The mechanical fallback only handles numeric boundaries on a function's own parameters.** A
  boundary buried behind a computed expression (like `len(pw) < 8`) isn't recognized as "generic" even
  though it's still mechanical in spirit — it falls to the LLM path like a genuinely semantic gap would.
- **The subprocess sandbox is a timeout and a temp directory, not a security sandbox** — adequate for
  mutating this project's own small, known, trusted module, not for running mutation testing against
  arbitrary third-party code.
- **One module, six functions.** This doesn't attempt cross-file or cross-function mutation testing,
  where a mutant's effect on behavior can depend on how multiple functions interact.
