# Verify

Status: PASS for offline preparation. Live run `p01-records-dev-v6`: authorized on 2026-12-27; result in the last section once closed.

Evidence in `artifacts/evidence/plain-conflict-rule-081/`: `check-full.txt` (233 tests and six fake runners, exit 0), `fixture.txt` (24 of 24 with written reference answers: plumbing only), `candidate-before-tickets.sha256` (prompt, `records.py`, `core.py`, committed before the tickets, unchanged after). Lab guard: 101 tests; transport and token window: 25 tests; all passed.

- Startup wait: read from the code, the catalog step can take up to about 64 seconds (five keys, three tries of 4 seconds, short pauses). This explains the v5 stop but was not observed directly, so it stays the likely cause.
- Grader v6 agrees with the owner as before (16 of 18 and 23 of 24). The denied-status gap was found on a written reference answer, before any v6 run.
- The same author wrote the candidate and the tickets: they are new to the model, not independent.
- The usage ledger has 752 provider attempts for P01 under a separate limit of 1,000. After this run (up to 848) a full holdout of 168 calls would no longer fit; that needs an owner decision before the holdout.
