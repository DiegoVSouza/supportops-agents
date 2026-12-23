# Verify

Status: PASS for offline preparation. Live run `p01-records-dev-v4` authorized on 2026-12-23, waiting for free-key capacity; result in the last section once closed.

Evidence in `artifacts/evidence/language-and-parts-079/`: `check-full.txt` (230 tests and six fake runners, exit 0), `fixture.txt` (24 of 24 with written reference answers: plumbing only), `capacity.txt`, `candidate-before-tickets.sha256` (prompt, `records.py`, `core.py`, committed in `f46fdfd` before the tickets, unchanged after). Lab guard: 98 tests; transport and token window: 25 tests; all passed.

- The language detector is right on 90 of 90 earlier development tickets. On the 24 new ones it is undecided on two (017 and 021) and never wrong. It was left as it is, because the candidate was already frozen.
- Grader v4 agrees with the owner as before (16 of 18 and 23 of 24).
- The same author wrote the candidate and the tickets: they are new to the model, not independent.
