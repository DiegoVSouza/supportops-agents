# Verify

Status: PASS for offline preparation. Live run COMPLETE on 2026-12-22 under lab phase 079.

`artifacts/evidence/core-dev-candidate-073/`: `token-red.txt`, `red.txt`, `guard-red.txt` (failing before the change), `token.txt`, `guard.txt` (117 passed with the token tests), `unittest.txt` (173, exit 0), `fixture.txt` (oracle 18 of 18, plumbing only), `check-fast.txt` (exit 0), `token-window-now.txt` (exit 1 at 12:08 local: 198085 of 200000 used).

## Live result

`p01-dev-v4` completed 18 of 18 trials and passed 12 (Wilson 95%: 0.4375 to 0.8372) in 66 provider calls. Failed checks: required facts missing in 5 trials, wrong category in 1. No contract failure, forbidden outcome, wrong action, wrong escalation or wrong stop reason. Evidence: `artifacts/evals/live/p01-dev-v4/report.json`, `artifacts/evidence/core-dev-candidate-073/live-run.txt`.

`p01-dev-v2` passed 7 of the same 18 cases with the previous prompt. This is development data used to revise the prompt, with one trial per case, so it is not a quality claim. `p01-live-019` passed in v2 and failed here. The holdout was not opened and no approved quality campaign exists for P01. The campaign is closed.
