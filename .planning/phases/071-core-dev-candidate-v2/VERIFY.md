# Verify

Status: PASS for preparation. Live development run authorized (owner reply "faz") and COMPLETE: 7 of 18 passed.

Evidence in `artifacts/evidence/core-dev-candidate-071/`:
- `red.txt`: new tests before the change, exit 1.
- `unittest.txt`: 170 tests, exit 0.
- `guard-red.txt`, `guard.txt`: root guard test before (exit 1) and both guard suites after (112 passed, exit 0).
- `fixture.txt`: real CLI with the no-network oracle, 18 of 18, exit 0. Plumbing proof, not model evidence.
- `check-fast.txt`: exit 0.

One correction during the work: the first draft of the input-bound test gave the classifier accumulated state it never receives (it is the first step). The test now builds each step's real upstream state; the 2048 limit is unchanged.

## Live run `p01-dev-v2` (2026-12-22, development only)

Command, output and exit code 0: `artifacts/evidence/core-dev-candidate-071/live-run.txt`. Records: `artifacts/evals/live/p01-dev-v2/`.

- 18 of 18 trials completed, 66 provider calls, 19464 input and 3806 output tokens, estimated USD 0.0026016 at policy price (billed amount UNKNOWN).
- Passed 7 of 18 (Wilson 95% 0.2031 to 0.6138).
- Failed checks: `facts_missing` 8, `wrong_category` 6 (a trial can have both). Zero wrong action, escalation, stop reason or agent order; zero forbidden outcomes and contract failures.
- Failed cases: 003, 010, 011, 020, 021, 029, 030, 037, 038, 045, 053.

Reused cases and a prompt written after reading dev-v1 results: not quality evidence, and not comparable as a measured improvement over dev-v1 (3 graded trials).
