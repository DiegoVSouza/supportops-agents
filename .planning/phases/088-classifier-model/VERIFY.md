# Verify

Status: run COMPLETE on 2026-12-27, the larger model did NOT pass. 64 paid calls to `openai/gpt-oss-120b` through OpenRouter pinned to Groq, 29,528 input and 7,577 output tokens, USD 0.01369031 of the USD 0.10 cap. No failure and no invalid JSON.

| | gpt-oss-20b (closed run, same question and phrases) | gpt-oss-120b |
|---|---|---|
| Contradictions found, of 32 | 15 | 23 |
| False conflicts, of 32 | 2 | 3 |
| Escalated | 0 | 1 |
| Wrong categories, of 64 | 3 | 7 |

| Criterion, written before the run | Result |
|---|---|
| At least 26 of 32 found | FAIL: 23 (72%) |
| At most 2 false conflicts | FAIL: 3 |
| At most 1 escalation | PASS: 1 |
| At most 5 wrong categories | FAIL: 7 |

- The larger model found 11 contradictions that the smaller one missed and missed 3 that it found (exact two-sided sign test p = 0.06): better at this, not proven better, and worse at categories here.
- By the rule of the SPEC, the agent keeps `gpt-oss-20b` and the weakness is documented and accepted: with the current model and question, about half of the contradictions in new wording (15 of 32) are found.

One run per model, one author for phrases and labels, no independent review. Development evidence for one step, not approved quality.

Checks before the run: 258 tests, exit 0, in 5 parallel parts; sealed holdout check valid. Evidence: `artifacts/evals/live/p01-classifier-model-v1/{manifest,report}.json`, `artifacts/evals/live/openrouter-spend.jsonl`, `artifacts/evidence/classifier-model-088/`. The model text is only in the git-ignored `answers.jsonl`.
