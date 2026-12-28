# Verify

Status: PARTIAL on 2026-12-28. The guards are in the code and tested, but the word rules MISSED their criteria on new phrases, twice. No model call. Effect on whole answers: PENDING.

| Criterion | Line | First 48 probes | Second 48, after one revision |
|---|---|---|---|
| Escalations found | 10 of 12 | 7: MISSED | 6: MISSED |
| Escalation near-misses escalated | 0 of 12 | 0 | 0 |
| Box problems found / near-misses wrong | 5 of 6 / at most 1 of 6 | 5 / 0 | 6 / 1 |
| Messages that never arrive found / near-misses wrong | 5 of 6 / at most 1 of 6 | 4: MISSED / 0 | 4: MISSED / 0 |
| Earlier development tickets and probes wrongly escalated | 0 | 0 | 0 |

- As written before the second check, there is no third round. The rules stay as a net under the model, because they add escalations without a false one so far. They do not solve the escalation of new wording: the same limit as the word rules of phase 085.
- One known false alarm: "The product page came up empty." classified `other` would be asked for an order number.
- Replay of 190 saved answers: the instruction guard caught the 1 leaked answer and no other, and the currency guard corrected the 2 known answers and no other. Those three were known when the guards were written.
- A leaked instruction now sends the ticket to a human. The customer no longer sees it, but such a ticket still counts as badly handled.
- The missing invoice is now called an invoice in the instruction; whether the model repeats it is PENDING.
- 288 tests, exit 0, in 6 parallel parts; sealed check valid without details. The holdout was not opened. Prompts and grader did not change.
- Seen and not changed, outside the owner's request: tickets 019 and 020 of v9 were classified `billing`, which the grader rejects and the holdout rule does not excuse.

Evidence: `artifacts/evidence/code-guards-095/`.
