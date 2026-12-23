# Verify

Status: offline preparation PASS; live run `p01-records-dev-v1` COMPLETE on 2026-12-23 (see the last section). The sections below describe the state before the run.

Evidence in `artifacts/evidence/records-task-grader-076/`: `red-records.txt` (failing before the Core change), `check-full.txt` (219 tests and six fake runners, exit 0), `fixture.txt` (24 of 24 with written reference answers: plumbing only, not quality), `capacity.txt`, and the grader results below. Lab guard: 95 tests, transport and token window: 25 tests, all passed.

## Task grader against known labels

| Set | Agreement | Bad accepted | Good rejected |
|---|---|---|---|
| Owner marks, all 18 | 16 | 0 | 2 (002, 019) |
| Owner marks, 10 certain | 10 | 0 | 0 |
| Owner marks, 8 doubtful | 6 | 0 | 2 (002, 019) |
| Set B, 26 new answers, first run | 13 | 10 of 14 | 3 of 12 |
| Set B after three general fixes | 16 | 10 of 14 | 0 |

- Order: criteria committed (`2d75539`), rules tuned on the reference answers and set A, then one first run on set B and on the owner's marks. Files `*-first.json` are those first runs. The three later fixes came from set B and did not change the owner result.
- Agreement on the 18 is weak evidence. The author had seen those answers and marks. The old prompt's meaningless question alone fails 14 of the 18, and prompt v6 no longer asks it. Without that rule the agreement is 17 of 18 and 046, marked bad, is accepted.
- 002 and 019 are the two doubtful marks the grader rejects, because both ask for the "step that failed".
- Set B was written by the same author, and most of its bad answers target the limits announced in the SPEC. Its rate is not an estimate of real answers; it shows the kind of error that passes.

**Conclusion: fixed rules are not enough.** They catch wrong values, IDs, dates, statuses, questions and decisions. They accept invented causes, promises, people and exceptions, reversed meaning, swapped values, and sentences that make no sense. A pass needs a second reading.

## Options for the second reading (owner decision, no model used so far)

| Option | Cost | Note |
|---|---|---|
| A. Owner marks the answers of the next run (recommended) | USD 0, 24 answers | also creates marks on new answers, needed to test any model grader |
| B. `gpt-oss-120b` on Groq | about 120 calls; estimate USD 0.04 at 0.15/0.60 per million tokens, or free plan | the price pages found disagree; limits must be confirmed; needs a guard change, since only the 20b model is admitted |
| C. Claude Sonnet 5.6 | about 120 calls; estimate USD 0.58 at 2/10 per million tokens | paid; paid spending is not authorized today |

Estimates assume 95 known answers plus 24 new ones, 900 input and 300 output tokens each; they are not measurements. B or C would first be tested on marked answers and would only add rejections.

## Capacity
The logical ledger holds 95 trials (380 reserved calls) of 744. This run reserves 96 at most and leaves 268, enough for a 168-call holdout.

## Limits
The policy search and the grader vocabulary were written with the development tickets in view. Records are synthetic. One trial per case. Owner marks come from one person.

# Live result, 2026-12-23

The owner authorized `p01-records-dev-v1` ("faz"). It completed 24 of 24 trials in 87 provider calls (24,954 input and 5,645 output tokens, estimated USD 0.003565, paid USD 0), in a process separate from the session, with no stop. Campaign closed. Evidence: `live-run.txt`, `report.json`, `trials.jsonl`.

The owner marked the 24 answers before seeing the grader's result: **12 good, 12 bad**. Three marks are doubtful (006, 015, 021).

| Grader against those marks | Agreement | Bad accepted | Good rejected |
|---|---|---|---|
| Original run, `task-grader-v1` (`comparison.json`) | 22 of 24 | 011 | 009 |
| Regraded with v1.1, after the marks were known | 23 of 24 | 011 | none |

- 009 was a grader defect: the model writes IDs with a typographic hyphen, which v1 did not read. v1.1 reads it. The closed run keeps its original scores.
- 011 is the announced blind spot: a wrong conclusion written without a number.
- Two correct rejections have weak reasons: 018 fails for wording while the owner's reason is the `max_steps` stop, and 020 fails only for the language. The grader could accept similar answers.
- Unlike the 18 earlier answers, these were new to the grader, so 22 of 24 is better evidence. It is still one reviewer, one trial per case, and tickets the author knew.

By kind of ticket, owner marks: record exists 8 of 11 good; escalation 2 of 2; nothing to consult 2 of 11.

Likely causes in the last group, from the prompt and payload: "ID or policy not found: say so" is applied when the ticket names no ID, the internal ticket ID in the payload is taken for a customer reference, and three runs ended at `max_steps` because the responder did not approve.

This is a development result, not approved quality, and not comparable with the word-grader scores.
