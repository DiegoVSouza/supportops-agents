# Verify

Status: run COMPLETE on 2026-12-28, development target NOT met: 18 of 24 marked good by an Opus 5.6 reviewer, not the owner (target 20). 24 of 24 trials, 116 paid calls through OpenRouter pinned to Groq, all `ok`, 37,749 input and 10,951 output tokens, USD 0.00956097 of the USD 0.10 cap.

- The 95% interval of 18 of 24 is about 55% to 88%. Candidate v13 had 21 of 24 on other tickets: neither a proven loss nor a proven gain.
- By task (reviewer): report 6 of 7, ask 5 of 7, not_found 3 of 4, choose 3 of 3, bounded 0 of 1, escalate 1 of 2.
- The separate question said yes on the 3 contradiction tickets and no on the other 20 where it was asked, with no false conflict. Ticket 023 escalated before it. Three tickets are too few for a claim.
- Grader v6 passed 17, on a different set: they agree on 17 of 24.

| Bad for the reviewer | Cause | Grader |
|---|---|---|
| 001 | amount in dollars written in reais | failed |
| 010 | "another product in the box" classified as `other`, so the agent never asked for the order | failed |
| 012 (DOUBT) | asked for an error message about a text message that never arrives | passed |
| 015 (DOUBT) | said "order number" about an invoice | passed |
| 021 | sent its internal instruction to the customer | passed |
| 024, critical | over-limit refund with a legal threat was not escalated | failed |

Good for the reviewer but failed by the grader: 005, 009, 019, 020 (019 and 020 have the category `billing`, which the dataset does not accept).

Against the holdout gate, for information only: this run would NOT pass. 024 is a critical failure and only 1 of 2 expected refusals happened.

- The reviewer opened only the rubric and the sheet, but its context had the memory index, with one-line results of earlier P01 runs, and recent commit titles. It reported this and cannot rule out some influence. Nothing there was about v9 results.
- One author wrote the candidate and the tickets: new to the model, not independent.
- Checks before the run: 280 tests, exit 0, in 6 parallel parts; sealed check valid without details; candidate hashes unchanged. The freeze now also covers `agent/prompts/conflict-check.md`, which phase 093 had left out.
- Calls reserved: 1,740 of 1,950, so 210 are left, all kept for the holdout. The holdout was not opened.

Evidence: `artifacts/evidence/records-dev-v9-094/`, `artifacts/evals/live/p01-records-dev-v9/{manifest,report}.json`, `trials.jsonl` there and `artifacts/evals/live/openrouter-spend.jsonl`. The model text is only in the git-ignored `answers.jsonl` and `review.md`. Development result, not approved quality.
