# Verify

Status: PASS for offline preparation. Live run authorized (owner reply "faz") and INCOMPLETE: stopped after 8 of 18.

Evidence in `artifacts/evidence/core-dev-candidate-072/`: `red.txt` (exit 1), `guard-red.txt` (exit 1), `guard.txt` (113 passed), `unittest.txt` (172 tests, exit 0), `fixture.txt` (oracle 18 of 18, plumbing only), `check-fast.txt` (exit 0).

`unittest-prompt-too-long.txt` keeps a failed run: the first v3 prompt pushed the classifier request of three older synthetic operations past the 2048 bound (5 failures). The prompt was shortened; no test or limit changed.

## Live run `p01-dev-v3` (2026-12-22, development only): INCOMPLETE

Evidence: `live-run.txt` (exit 2), `artifacts/evals/live/p01-dev-v3/`.

- Stopped before the 9th trial (`p01-live-019`, 0 calls) with `free_token_day_checkpoint`. No replay.
- 8 graded: 5 passed, 3 `facts_missing` (012, 037, 045); no other failed check in those 8. 29 calls, 8657 input and 1674 output tokens, estimated USD 0.001151475.
- Cause: the account's rolling 24-hour limit of 200000 tokens. At 12:05 local the window held 198085, of which 145208 from the two P05 confirmation campaigns.
- Miss in preparation: `capacity_check.py` counts requests only, not tokens, and no token check was made before the run.

10 cases were not run, including 020, 029, 030 and 053, which had `wrong_category` in v2. No comparison with v2 is drawn from a partial run.
