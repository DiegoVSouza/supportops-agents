# Verify

Status: PASS for offline preparation. Live run `p01-records-dev-v7`: PENDING.

Evidence in `artifacts/evidence/records-dev-v7-083/`: `check-full.txt` (237 tests and six fake runners, exit 0), `fixture.txt` (24 of 24 with written reference answers: plumbing only), `candidate-before-tickets.sha256` (candidate committed before the tickets, unchanged after). Lab guard: 103 tests; transport and token window: 25 tests; all passed.

- The same author wrote the candidate and the tickets: they are new to the model, not independent.
- Ticket 007 was changed once before any call, from a price to a duration, because the grader accepts only durations as policy facts.
