# 078 - The code chooses the next step (Core candidate v8)

Owner reply 2026-12-23: "continua fazendo em loop e usa um agente com opus 5.6 como reviewer pode ir fazendo ate conseguir 80% de aprovação". Target: 20 of 24 good by reviewer-v1.

In `p01-records-dev-v2` the reviewer marked 9 of 24 good: 7 of 7 with a record, 1 of 2 escalations, 1 of 15 without a record. Three causes: the model set `approved: false` because data was missing (12 trials); it asked "what is wrong" when the ticket said it; it skipped the contradiction instruction.

## Requirements
1. `next_step` in `records.py` picks the responder's instruction from the lookup results. The classifier only flags `CONFLICT:` or `ENDLESS:` at the start of its summary. The wording is general product logic, with no per-ticket text.
2. A context without a record does not reach the responder.
3. `approved` is false only when the response claims an action or asks for a password.
4. Grader v3, two general rules: a denied status ("not delivered") is not a claim of that status; an `ask` case fails when it also asks for the problem and the case does not need it.
5. New campaign `p01-records-dev-v3`: 24 new tickets and records, written after the prompt is committed; the prompt does not change after.

Unchanged: 2,048 bound, four calls, closed campaigns, holdout unopened. The 744-call cap became 1,028 by owner decision on 2026-12-23.

## Judge
`evals/graders/reviewer-v1/`: a blind Opus 5.6 subagent agreed with the owner on 39 of 42 already marked answers. It replaces the owner's marks only for development runs. A development result is not approved quality.
