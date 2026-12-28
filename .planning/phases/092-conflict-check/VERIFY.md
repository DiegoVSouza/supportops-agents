# Verify

Status: run COMPLETE on 2026-12-28. Both new variants PASS; by the rule of the SPEC the 20b is taken. 192 paid calls through OpenRouter pinned to Groq, no failure, no invalid JSON, USD 0.03722684 of the USD 0.25 cap.

| Variant | Contradictions found, of 32 | Refund with no transaction, of 16 | Cancel and still receive, of 16 | False conflicts, of 32 | Tokens in / out per call |
|---|---|---|---|---|---|
| `current` (20b) | 9 | 6 | 3 | 5 | 358 / 84 |
| `check_20b` | 30 | 16 | 14 | 1 | 509 / 275 |
| `check_120b` | 32 | 16 | 16 | 0 | 509 / 279 |

| Criterion, written before the phrases | `check_20b` | `check_120b` |
|---|---|---|
| At least 29 of 32 found | PASS: 30 | PASS: 32 |
| At most 2 false conflicts | PASS: 1 | PASS: 0 |

- The code rules found nothing that the question missed and added one false conflict to each new variant: where the separate question runs, they should not also decide.
- The change was the package (one task, examples, medium reasoning, more room), so the gain is not attributed to one part.
- These phrases were harder for the current question than the earlier ones (9 of 32 against 15).
- The same author wrote the question, the phrases and the labels, and the examples describe the same two types of contradiction. Real customers may write others. 32 of 32 has a 95% interval that starts near 89%; 30 of 32 starts near 80%.

Checks before the run: 272 tests, exit 0, in 5 parallel parts. Evidence: `artifacts/evals/live/p01-conflict-check-v1/{manifest,report}.json`, `artifacts/evals/live/openrouter-spend.jsonl`, `artifacts/evidence/conflict-check-092/`. The model text is only in the git-ignored `answers.jsonl`. Development evidence for one step, not approved quality.
