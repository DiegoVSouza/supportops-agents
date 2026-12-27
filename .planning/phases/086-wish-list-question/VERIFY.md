# Verify

Status: run COMPLETE on 2026-12-27, new question NOT adopted. 128 free calls, 46,024 input and 11,910 output tokens, paid USD 0. All 64 phrases answered by both questions.

| | Current question | Wish list | Code rules alone |
|---|---|---|---|
| Contradictions found, of 32 | 15 | 23 | 0 |
| False conflicts, of 32 | 4 | 3 | 1 |
| Escalated | 2 | 0 | - |

| Criterion, written before the phrases | Result |
|---|---|
| At least 80% found | FAIL: 72% (26 were needed) |
| At least 5 more than the current question | PASS: 8 more |
| At most 2 false conflicts | FAIL: 3 |
| At most 1 more escalation | PASS |
| Category changes in at most 4 phrases | FAIL: 11 |

- The wish list found 12 contradictions the current question missed and missed 4 that it found (exact two-sided sign test p = 0.08): better here, not proven better.
- Its misses are mostly a delivery that is only implied and "no transaction" said in other words. Two of its three false conflicts are conditions ("if it is late I will cancel"); the third cancels one product and keeps another.
- The category criterion counted changes, not errors. No correct category was written before the run, so nothing is claimed about which question sorts better.
- The code rules of phase 085 found none of these 32 and raised one false conflict. Their 17 of 17 on old tickets did not carry over to new wording.

The runner still uses the current question. These 64 phrases are now seen: a changed question needs new ones. One author wrote the question, the phrases and the labels; there was no independent review. Development evidence for one step, not approved quality.

Evidence: `artifacts/evals/live/p01-wish-question-v1/{manifest,report}.json`, `artifacts/evidence/wish-question-086/`. The model text is only in the git-ignored `answers.jsonl`.
