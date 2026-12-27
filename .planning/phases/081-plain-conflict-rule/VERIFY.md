# Verify

Status: PASS for offline preparation. Live run `p01-records-dev-v6`: INCOMPLETE on 2026-12-27, target not met; see the last section.

Evidence in `artifacts/evidence/plain-conflict-rule-081/`: `check-full.txt` (233 tests and six fake runners, exit 0), `fixture.txt` (24 of 24 with written reference answers: plumbing only), `candidate-before-tickets.sha256` (prompt, `records.py`, `core.py`, committed before the tickets, unchanged after). Lab guard: 101 tests; transport and token window: 25 tests; all passed.

- Startup wait: read from the code, the catalog step can take up to about 64 seconds (five keys, three tries of 4 seconds, short pauses). This explains the v5 stop but was not observed directly, so it stays the likely cause.
- Grader v6 agrees with the owner as before (16 of 18 and 23 of 24). The denied-status gap was found on a written reference answer, before any v6 run.
- The same author wrote the candidate and the tickets: they are new to the model, not independent.
- The usage ledger has 752 provider attempts for P01 under a separate limit of 1,000. After this run (up to 848) a full holdout of 168 calls would no longer fit; that needs an owner decision before the holdout.

## Live result (2026-12-27, campaign closed)
`p01-records-dev-v6` INCOMPLETE: 21 of 24 trials, 86 provider calls, all `ok`, paid USD 0. Development result, not approved quality; the holdout was not opened.

- Stop: case 022, reason `provider_timeout_uncertain`, after 2 calls. The delay was local: the second call was reserved 35.2 seconds after the first, right at the 35-second limit, and the provider then answered it. No replay.
- Cause of the slowness, measured: before every call the account guard starts 30 git processes. With the CPU at 100% from another program on the machine this took 17 to 22 seconds. The median gap between calls was 11.6 seconds in v6 against 1.7 to 2.3 in v1, v3 and v4. The same program started at 08:18, about 3 minutes before the v5 stop, so it is the likely cause there too. The 80-second startup wait of this phase did not cover this delay.
- A blind Opus 5.6 reviewer, not the owner, marked 15 of the 21 answers good (`reviewer-result.json`). Grader v6 passed 17 of 21 and agrees on 19. Target 20 of 24 not met.
- By task (reviewer): report 5 of 7, ask 4 of 6, not_found 3 of 4, choose 2 of 3, bounded 1 of 1.
- Bad answers: 001 false conflict, 004 said a value in the record was missing, 008 and 012 (reviewer in doubt) asked for something already said, 016 leaked the internal ticket subject, 018 missed contradiction.
- The false conflict of 001 happened with the v4 wording, so the v5 wording was not the only cause of that error.
- Taken together, v3 to v6 give 61 good of 83 answered. Tickets and candidates differ, so this is only a rough picture; wording changes have not shown a clear gain since v3.
- Limits: 916 calls reserved under the 1,092 cap, so 8 remain outside the 168 kept for the holdout. The ledger has 838 provider attempts under the separate limit of 1,000, so 162 remain and a full holdout of 168 no longer fits.
