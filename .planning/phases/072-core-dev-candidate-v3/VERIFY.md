# Verify

Status: PASS for offline preparation. Live run NOT AUTHORIZED, result PENDING.

Evidence in `artifacts/evidence/core-dev-candidate-072/`: `red.txt` (exit 1), `guard-red.txt` (exit 1), `guard.txt` (113 passed), `unittest.txt` (172 tests, exit 0), `fixture.txt` (oracle 18 of 18, plumbing only), `check-fast.txt` (exit 0).

`unittest-prompt-too-long.txt` keeps a failed run: the first v3 prompt pushed the classifier request of three older synthetic operations past the 2048 bound (5 failures). The prompt was shortened; no test or limit changed.
