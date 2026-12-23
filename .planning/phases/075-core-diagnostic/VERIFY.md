# Verify

Status: PASS for offline preparation. Live run COMPLETE on 2026-12-23 under lab phase 081. Marks received from the owner on 2026-12-23.

Evidence in `artifacts/evidence/core-diagnostic-075/`: `red.txt`, `guard-red.txt` (failing before the change, exit 1), `check-fast.txt` (185 tests, exit 0), `guard.txt` (119 passed in six parallel parts), `fixture.txt` (oracle 18 of 18, plumbing only, not a quality result). The sheet and the comparison were rehearsed on the fixture answers; an unmarked sheet was refused.

Capacity: the P01 logical ledger holds 77 trials (308 reserved calls) of 744. This run adds at most 72, which leaves 364, enough for the 168 of the unopened holdout.

## Live result

`p01-diag-v1` completed 18 of 18 trials in 66 provider calls (19653 input and 3813 output tokens, estimated USD 0.002617875, paid USD 0). The session closed after 7 trials, between trials, with no uncertain attempt and no `stop.json`; the remaining 11 ran later with the owner's approval. No case was sent twice. Evidence: `artifacts/evidence/core-diagnostic-075/live-run.txt`.

## Grader against the owner's marks

The marks were supplied before the grader score was shown. Evidence: `artifacts/evals/live/p01-diag-v1/comparison.json`.

| | Marked good | Marked bad | Total |
|---|---|---|---|
| Grader passed | 4 | 10 | 14 |
| Grader failed | 1 | 3 | 4 |
| Total | 5 | 13 | 18 |

- They agree on 7 of 18. The grader is mostly too lenient: it accepted 10 answers marked bad and rejected 1 marked good (038, category only).
- Eight marks were flagged as uncertain (001, 002, 003, 019, 020, 021, 030, 038). Four of the ten wrongly accepted answers are among them. Six are not: 010, 011, 028, 029, 046, 053.
- Likely causes, from reading the term groups and the prompt: the grader looks for words, so an answer can name the topic without doing the task; and the v5 responder instruction asks for "which reference or step failed", wording that also satisfies several term groups. Prompt gains measured by this grader may therefore be wording, not better answers.
- Some cases ask for a lookup or a published policy, but the Core boundary supplies no invoice, order or policy data, so the prompt alone cannot meet them.

## Same prompt, two runs

`p01-dev-v5` passed 11 of 18 and this run 14 of 18 with the same prompt and cases. 011, 020 and 046 changed from fail to pass; no case changed the other way. A difference of this size between versions is not evidence of improvement.

## Consequence

The 7, 12, 11 and 14 of 18 scores of the development runs are grader scores, not answer quality. The holdout should stay unopened until the grader is fixed: its term groups follow the same rule. This is one reviewer, one trial per case and development data; it is not a quality claim.
