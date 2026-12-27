# Verify

Status: PASS for offline preparation. Live run `p01-records-dev-v5`: INCOMPLETE on 2026-12-27, target not met; see the last section.

Evidence in `artifacts/evidence/ask-only-missing-080/`: `check-full.txt` (232 tests and six fake runners, exit 0), `fixture.txt` (24 of 24 with written reference answers: plumbing only), `capacity.txt`, `candidate-before-tickets.sha256` (prompt, `records.py`, `core.py`, committed in `b935e79` before the tickets, unchanged after). Lab guard: 100 tests; transport and token window: 25 tests; all passed.

- The language detector is right on 120 of 120 development tickets; its word list was extended after two v4 tickets were undecided.
- Grader v5 agrees with the owner as before (16 of 18 and 23 of 24). Its new wording rule came from a written reference answer, before any v5 run.
- The same author wrote the candidate and the tickets: they are new to the model, not independent.
- Invalid model JSON refused by the provider is now a failed case in this campaign only. It needs the exact status, code and attempt in the usage ledger; the usage of that call stays unknown and the ledger keeps the full reservation.
- Shared transport: P00 (45 tests) and P05 (21) pass; P04 has one failure (`test_applied_migration_rechecks_without_reacquiring_campaign_lease`) that compares the account policy with a hash superseded on 2026-11-06, unrelated to this change.

## Capacity
Not ready on 2026-12-23. Free-key calls are ready at 2026-12-24T11:34:33Z.

## Live result (2026-12-27, campaign closed)
`p01-records-dev-v5` INCOMPLETE: 17 of 24 trials, 68 provider calls, paid USD 0. Development result, not approved quality; the holdout was not opened.

- Stop: case 018, reason `provider_timeout_uncertain`. The local transport process gave no reply within 35 seconds. The usage ledger has no attempt for that case, so no chat call is recorded as sent. The cause of the delay is unknown. No replay; its 4 calls stay reserved.
- A blind Opus 5.6 reviewer, not the owner, marked 11 of the 17 answers good (`reviewer-result.json`). Grader v5 passed 11 of 17 and agrees on 13. The target of 20 of 24 was out of reach once the run stopped.
- By task (reviewer): report 4 of 7, ask 5 of 6, not_found 2 of 4. The choose and bounded tickets were not reached.
- Main failure, a regression: the classifier flagged `CONFLICT:` on 3 plain questions (002, 016, 017), and all 3 answers were bad. In v3 and v4 it flagged only true conflicts (5 flags in 45 answers). Candidate v10 had reworded that instruction, which is the likely cause; it was not tested in isolation.
- Other bad answers: 001 gives the invoice date as the payment date (reviewer in doubt), 007 has the wrong category (reviewer in doubt), 013 asks for something the ticket already said.
- Ledger: 207 reserved trials, 828 calls. With 168 kept for the holdout under the 1,028 cap, 32 calls remain, which is less than one 24-ticket run.
- The automatic start planned for 2026-12-24 did not happen: the waiting shell ended early. Capacity was checked again right before the start on 2026-12-27 and both checks passed.
