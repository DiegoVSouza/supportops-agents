# Verify

Status: PASS for offline preparation. No provider call. The effect on the answers is PENDING a live run, which needs its own owner authorization.

Evidence in `artifacts/evidence/code-decides-more-082/`: `check-full.txt` (237 tests and six fake runners, exit 0) and `replay.json`.

Replay of the saved classifier outputs of v3 to v6 (81 answered tickets that are not escalations):

| Right decision | Before | Now |
|---|---|---|
| Next step | 75 | 81 |
| Category | 75 | 78 |
| Whether to ask what is wrong with a charge | 78 | 81 |

- 9 of the 22 answers marked bad came from a wrong decision that is now right. No answer marked good gets a wrong decision.
- These tickets were used to write the rules, so the numbers show that the rules work as written, not how they do on new tickets. They measure the decision, not the text of the answer.
- The classifier instruction became shorter; how the model reacts to it is not known without calls.
- Tried and dropped: "a published policy is always category other" fixed one saved ticket and broke two.
- Known gaps: a contradiction written only as questions is not flagged by the model's word alone; unusual words for an unclear charge get only the request for the invoice number; a ticket with an invoice and an order keeps the model's category.
- The grader's sign-in rule may fail an answer that asks only for the device or what was tried. It was not changed; the blind reviewer decides.
