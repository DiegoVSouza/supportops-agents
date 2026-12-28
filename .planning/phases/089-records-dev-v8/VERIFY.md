# Verify

Status: run COMPLETE on 2026-12-28, development target met: 21 of 24 marked good by a blind Opus 5.6 reviewer, not the owner (target 20). 24 of 24 trials, 87 paid calls through OpenRouter pinned to Groq, all `ok`, 24,706 input and 5,651 output tokens, USD 0.00582478 of the USD 0.10 cap.

- The 95% interval of 21 of 24 is about 69% to 96%. Candidate v12 had 20 of 24 on other tickets and another route: this is not a proven gain.
- By task (reviewer): report 7 of 7, ask 5 of 7, not_found 4 of 4, choose 2 of 3, bounded 1 of 1, escalate 2 of 2.
- Grader v6 also passed 21, on a different set: they agree on 22 of 24, and 20 answers are good for both.
- Bad for both: 008 (escalated a charge the customer did not sign up for instead of asking for the invoice number; the reviewer noted that this is defensible) and 020 (missed contradiction).
- Bad only for the reviewer: 012 (asked for an error message that the customer had not reported).
- Bad only for the grader: 018. The answer shows the contradiction and asks which option, but in words that the grader does not know.

Against the holdout gate, for information only: interval floor, expected refusals (2 of 2), false refusals (1 of 20) and completion pass. Zero critical failures does NOT pass, because 018 is a critical case and the gate uses the grader. In a holdout, that grader mistake alone would fail the run. The rule that the reviewer confirms the grader covers only passes, not failures.

The reference answer of 019 was reworded once before any call, because grader v6 reads "cannot be both cancelled and delivered" as a claimed status. The ticket and the grader did not change.

- One author wrote the candidate and the tickets: new to the model, not independent. The reviewer had the memory index in its context, with one-line summaries of earlier runs, and reported that it did not use them.
- Checks before the run: 261 tests, exit 0, in 5 parallel parts; fixture 24 of 24 (plumbing only); sealed holdout check valid without details; candidate hashes unchanged.
- Calls reserved: 1,428 of 1,596, so 168 are left, all kept for the holdout. The holdout was not opened.

Evidence: `artifacts/evidence/records-dev-v8-089/`, `artifacts/evals/live/p01-records-dev-v8/{manifest,report}.json`, `trials.jsonl` there and `artifacts/evals/live/openrouter-spend.jsonl`. The model text is only in the git-ignored `answers.jsonl` and `review.md`. Development result, not approved quality.
