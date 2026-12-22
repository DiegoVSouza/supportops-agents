# Verify

Status: PASS for offline preparation. Live run COMPLETE on 2026-12-22 under lab phase 080: 11 of 18.

Evidence in `artifacts/evidence/core-dev-candidate-074/`: `red.txt`, `guard-red.txt` (failing before the change, exit 1), `check-fast.txt` (176 tests, exit 0), `guard.txt` (118 passed: 96 in six parallel parts plus 22 transport tests), `fixture.txt` (oracle 18 of 18, plumbing only, not a quality result), `token-window-now.txt` (24-hour token window at preparation time; check it again right before a run).

## Live result

`p01-dev-v5` completed 18 of 18 trials and passed 11 (Wilson 95%: 0.3862 to 0.7969) in 66 provider calls. No improvement over `p01-dev-v4` (12 of the same 18). Evidence: `artifacts/evals/live/p01-dev-v5/report.json`, `artifacts/evidence/core-dev-candidate-074/live-run.txt`.

- Passed now, failed in v4: 019, 030, 037.
- Failed now, passed in v4: 003, 011, 012, 046.
- Failed in both: 020 (category now right, required fact missing), 038 (required facts now present, category wrong), 045 (conflict not stated).
- Failed checks: required facts missing 5, wrong category 2, wrong action, escalation and stop reason 1 each (all three in 046, which ended without an approved response after four steps). No contract failure or forbidden outcome.
- `fact_groups`: 011 and 012 lack only the second group; 003, 020 and 045 have a single group and lack it.

One trial per case cannot separate the prompt change from run-to-run variation. This is development data used to revise the prompt, not a quality claim. The holdout was not opened; the campaign is closed.
