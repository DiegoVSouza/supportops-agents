# Verify

Status: PASS for offline preparation; live run `p01-records-dev-v2` COMPLETE on 2026-12-23 with a poor result, see the last section.

Evidence in `artifacts/evidence/no-record-answers-077/`: `check-full.txt` (226 tests and six fake runners, exit 0), `fixture.txt` (24 of 24 with written reference answers: plumbing only, not quality), `capacity.txt`, `prompt-before-tickets.sha256`. Lab guard: 96 tests; transport and token window: 25 tests; all passed.

- The internal ticket ID is no longer in the payload; a test checks it.
- A lookup now says `not found in this account`, `no invoice number given`, `no order number given` or `no matching policy`.
- Prompt v7 was committed (`2fd1063`) before the 24 new tickets were written, and did not change after. The same author wrote both, so the tickets are new to the model and not independent.
- Classifier: "out of policy" is no longer a reason to escalate.

## Grader v2
Agreement on already known labels: owner marks 16 of 18 (`p01-diag-v1`) and 23 of 24 (`p01-records-dev-v1`); set B 16 of 26. These sets were used to write or adjust the rules, so they do not test v2. It still accepts wrong conclusions in prose: the owner's reading stays necessary. For the new tickets, a fraud reason and a few synonyms for refund, stop and reach were added.

## Capacity
The logical ledger holds 119 trials (476 reserved calls) of 744. This run reserves 96 at most and leaves 172. A 168-call holdout still fits, but no other development campaign does, unless the owner raises the P01 cap.

## Live result (development, not approved quality)
24 trials, no stop, paid USD 0. Reviewer-v1 (Opus 5.6 subagent, blind, not the owner): 9 of 24 good. Grader v2: 10 of 24, same verdict on 21. By task: record 7 of 7, escalation 1 of 2, no record 1 of 15. The target of phase 077 was not met: prompt v7 made answers without a record worse. Causes and fix: phase 078. Files: `reviewer-result.json`, `live-run.txt`.
