# Verify

Status: PASS for offline preparation. Live run `p01-records-dev-v3` NOT RUN: it would use calls kept for the holdout, an owner decision.

Evidence in `artifacts/evidence/code-chosen-step-078/`: `check-full.txt` (227 tests and six fake runners, exit 0), `fixture.txt` (24 of 24 with written reference answers: plumbing only), `capacity.txt`, `prompt-before-tickets.sha256` (prompt and `records.py`, committed in `1bde540` before the tickets, unchanged after). Lab guard: 97 tests; transport and token window: 25 tests; all passed.

Grader v3 agrees with the reviewer on 24 of 24 closed `p01-records-dev-v2` answers, but its two new rules came from those marks, so this proves nothing for new answers. Owner sets unchanged: 16 of 18 and 23 of 24.

The same author wrote the prompt, the step rules and the tickets: the tickets are new to the model, not independent.

## Capacity
Ledger: 143 trials, 572 reserved calls of 744. This run leaves 76, too few for a 168-call holdout or for another development run.
