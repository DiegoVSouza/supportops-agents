# Verify

Status: PASS for offline preparation. Live run NOT AUTHORIZED, result PENDING.

Evidence in `artifacts/evidence/core-dev-candidate-071/`:
- `red.txt`: new tests before the change, exit 1.
- `unittest.txt`: 170 tests, exit 0.
- `guard-red.txt`, `guard.txt`: root guard test before (exit 1) and both guard suites after (112 passed, exit 0).
- `fixture.txt`: real CLI with the no-network oracle, 18 of 18, exit 0. Plumbing proof, not model evidence.
- `check-fast.txt`: exit 0.

One correction during the work: the first draft of the input-bound test gave the classifier accumulated state it never receives (it is the first step). The test now builds each step's real upstream state; the 2048 limit is unchanged.
