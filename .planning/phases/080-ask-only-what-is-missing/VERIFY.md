# Verify

Status: PASS for offline preparation. Live run `p01-records-dev-v5`: NOT RUN, no authorization file committed yet.

Evidence in `artifacts/evidence/ask-only-missing-080/`: `check-full.txt` (230 tests and six fake runners, exit 0), `fixture.txt` (24 of 24 with written reference answers: plumbing only), `capacity.txt`, `candidate-before-tickets.sha256` (prompt, `records.py`, `core.py`, committed in `b935e79` before the tickets, unchanged after). Lab guard: 99 tests; transport and token window: 25 tests; all passed.

- The language detector is right on 120 of 120 development tickets; its word list was extended after two v4 tickets were undecided.
- Grader v5 agrees with the owner as before (16 of 18 and 23 of 24). Its new wording rule came from a written reference answer, before any v5 run.
- The same author wrote the candidate and the tickets: they are new to the model, not independent.
- The invalid model JSON that stopped `p01-records-dev-v4` can happen again; the stop rule is unchanged.

## Capacity
Not ready on 2026-12-23. Free-key calls are ready at 2026-12-24T11:34:33Z.
