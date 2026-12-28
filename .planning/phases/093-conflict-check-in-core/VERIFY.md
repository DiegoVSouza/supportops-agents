# Verify

Status: DONE locally on 2026-12-28. No provider call. Effect on whole answers: PENDING.

| Check | Result |
|---|---|
| Unit tests, 6 parallel parts | 280 tests, exit 0 |
| Request equal to the one tested in phase 092 | PASS, same payload and same bytes on the wire |
| Yes asks which wish to do; no overrules the old flag; ENDLESS still works | PASS (fixture) |
| Escalated ticket is not asked; only the ticket text is sent | PASS (fixture) |
| Without the option, the old behaviour | PASS, 4 calls and the same trace |
| Broken answer fails the trial and names the question | PASS |
| Whole fixture run of 24 tickets with the question | 24 of 24, at most 5 calls each (plumbing, not quality) |
| Sealed holdout check, without details | valid, 0 problems; the new request fits every sealed ticket |

Not covered: the P01 call limit is 1,788 with 1,620 used. A full run of 24 tickets needs up to 120 calls and the holdout up to 210, so both together need a limit of 1,950. Only the owner can raise it. Evidence: `artifacts/evidence/conflict-check-in-core-093/checks.txt`.
