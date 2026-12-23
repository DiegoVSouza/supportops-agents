# Verify

Status: PASS for offline preparation. Live run `p01-records-dev-v3` authorized on 2026-12-23; result in the last section once closed.

Evidence in `artifacts/evidence/code-chosen-step-078/`: `check-full.txt` (228 tests and six fake runners, exit 0), `fixture.txt` (24 of 24 with written reference answers: plumbing only), `capacity.txt`, `prompt-before-tickets.sha256` (prompt and `records.py`, committed in `1bde540` before the tickets, unchanged after). Lab guard: 97 tests; transport and token window: 25 tests; all passed.

Grader v3 agrees with the reviewer on 24 of 24 closed `p01-records-dev-v2` answers, but its two new rules came from those marks, so this proves nothing for new answers. Owner sets unchanged: 16 of 18 and 23 of 24.

The same author wrote the prompt, the step rules and the tickets: the tickets are new to the model, not independent.

## Capacity
Ledger: 143 trials, 572 reserved calls. On 2026-12-23 the owner raised the cap from 744 to 1,028 and authorized this run (see decisions.md); after it 360 calls stay, 168 of them kept for the holdout.

## Live result (development, not approved quality)
`p01-records-dev-v3` COMPLETE on 2026-12-23: 24 trials, no stop, paid USD 0. Reviewer-v1 (blind Opus 5.6 subagent, not the owner): 18 of 24 good, target 20. Grader v3: 16 of 24, same verdict on 20. Without a record: 12 of 15. The reviewer's session showed the memory index and the owner's message with the 80% target; it reported not using them. Bad answers: three in the wrong language, two misread or incomplete records, one question the customer could not answer. Fix: phase 079. Files: `reviewer-result.json`, `live-run.txt`.
