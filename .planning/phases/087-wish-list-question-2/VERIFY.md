# Verify

Status: run COMPLETE on 2026-12-27, new question NOT adopted. This line of work is closed. 128 paid calls through OpenRouter pinned to Groq, 45,808 input and 11,132 output tokens, USD 0.00964448 of the USD 0.10 cap. No failure and no invalid JSON; all 64 phrases answered by both questions.

| | Current question | Wish list | Code rules alone |
|---|---|---|---|
| Contradictions found, of 32 | 15 | 15 | 1 |
| False conflicts, of 32 | 2 | 1 | 1 |
| Escalated | 0 | 0 | - |
| Wrong categories, of 64 | 3 | 6 | - |

| Criterion, written before the phrases | Result |
|---|---|
| At least 48 phrases answered by both | PASS: 64 |
| At least 80% found | FAIL: 47% (26 were needed) |
| At least 5 more than the current question | FAIL: 0 more |
| At most 2 false conflicts | PASS: 1 |
| At most 1 more escalation | PASS |
| At most 2 more wrong categories | FAIL: 3 more |

- Each question found 6 contradictions that the other missed. The gain of phase 086 (23 against 15) did not repeat. The question, the phrases and the route all changed since then, so the cause of the drop is not isolated.
- 60 of the 64 answers contained the list. In 13 of the 32 contradictions the model listed only one wish: it followed the format but did not see the second wish.
- About half of the contradictions in new wording pass unnoticed with the current question. That weakness stays open.

The runner keeps the current question. The free admission (root phase 095) was never used: its manifest is kept as `manifest-095-unused.json`. One author wrote the question, phrases and labels; no independent review. Development evidence for one step, not approved quality.

Checks before the run: 254 tests, exit 0 (`artifacts/evidence/wish-question-087/check-full-openrouter.txt`). Evidence: `artifacts/evals/live/p01-wish-question-v2/{manifest,report}.json`, `artifacts/evals/live/openrouter-spend.jsonl`, `artifacts/evidence/wish-question-087/`. The model text is only in the git-ignored `answers.jsonl`.
