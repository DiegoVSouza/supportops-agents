# Verify

Status: PASS for offline preparation. Live run `p01-records-dev-v4` INCOMPLETE on 2026-12-23; result in the last section.

Evidence in `artifacts/evidence/language-and-parts-079/`: `check-full.txt` (230 tests and six fake runners, exit 0), `fixture.txt` (24 of 24 with written reference answers: plumbing only), `capacity.txt`, `candidate-before-tickets.sha256` (prompt, `records.py`, `core.py`, committed in `f46fdfd` before the tickets, unchanged after). Lab guard: 98 tests; transport and token window: 25 tests; all passed.

- The language detector is right on 90 of 90 earlier development tickets. On the 24 new ones it is undecided on two (017 and 021) and never wrong. It was left as it is, because the candidate was already frozen.
- Grader v4 agrees with the owner as before (16 of 18 and 23 of 24).
- The same author wrote the candidate and the tickets: they are new to the model, not independent.

## Live result (development, not approved quality)
`p01-records-dev-v4` INCOMPLETE on 2026-12-23: 21 of 24 trials finished, then the provider rejected the classifier's output of case 022 (HTTP 400, `json_validate_failed`) and the stop rule ended the campaign. No replay. Paid USD 0. 85 provider calls: 84 completed and one failed, whose token usage is unknown.

Reviewer-v1 (blind Opus 5.6 subagent, not the owner): 17 good of 21 answered. The three missing answers are not counted as good, so the target of 20 of 24 was not met; the share of the 21 is not a substitute for it. Grader v4: 18 of 21, same verdict on 18. The reviewer's session loaded the memory index and commit titles by itself; it reported not using them.

Bad answers: a promise of a future notice that no record holds; two questions about something the customer had already said; one contradiction not flagged by the classifier. Fix: phase 080. Files: `reviewer-result.json`, `live-run.txt`.
