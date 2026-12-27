# Verify

Status: PASS for offline preparation. Live run `p01-records-dev-v7`: COMPLETE on 2026-12-27, development target met (20 of 24 by the blind reviewer); see the last section.

Evidence in `artifacts/evidence/records-dev-v7-083/`: `check-full.txt` (237 tests and six fake runners, exit 0), `fixture.txt` (24 of 24 with written reference answers: plumbing only), `candidate-before-tickets.sha256` (candidate committed before the tickets, unchanged after). Lab guard: 103 tests; transport and token window: 25 tests; all passed.

- The same author wrote the candidate and the tickets: they are new to the model, not independent.
- Ticket 007 was changed once before any call, from a price to a duration, because the grader accepts only durations as policy facts.

## Live result (2026-12-27, campaign closed)
`p01-records-dev-v7` COMPLETE: 24 of 24 trials, 90 provider calls, all `ok`, 30,933 tokens, paid USD 0. Development result, not approved quality; the holdout was not opened.

- A blind Opus 5.6 reviewer, not the owner, marked 20 of 24 good (`reviewer-result.json`): the target of 20 is met exactly. Grader v6 also passed 20, but on a different set: they agree on 20 of 24. The 95% interval of 20 of 24 is about 64% to 93%, so one run does not show that the true rate is 80%.
- By task (reviewer): report 6 of 7, ask 6 of 7, not_found 4 of 4, choose 1 of 3, bounded 1 of 1, escalate 2 of 2.
- Bad by the reviewer: 002 wrong currency symbol, 012 asked for things that do not help with an expired link, 018 and 019 missed contradictions (the model did not flag them and the code rule did not know the words).
- Only the grader failed 007 (category `shipping` for a policy question, right answer) and 009 (asked for the invoice number but not what is wrong with the amount). The review sheet does not tell the reviewer that 009 also needs the problem; counted strictly, the reviewer total would be 19.
- The batched account guard held: no startup or transport timeout, with the CPU around 70% busy when the run started.
- Limits: 1,012 calls reserved under the 1,180 cap, so 168 remain, all kept for the holdout. The ledger has 928 provider attempts under the separate limit of 1,000, so 72 remain and a holdout of 168 does not fit without an owner decision.
