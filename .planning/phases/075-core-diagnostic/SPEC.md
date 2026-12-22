# 075 - Diagnostic campaign p01-diag-v1: is the model or the grader wrong?

Owner reply 2026-12-22 to "prepare this P01 diagnostic round, without calling the model yet?": "faz". Offline only; the live run needs its own literal go.

`p01-dev-v4` passed 12 and `p01-dev-v5` 11 of the same 18 development cases. The grader looks for fixed words and no answer is stored, so a good answer in other words cannot be told from a bad one.

## Requirements
1. `p01-diag-v1` repeats the 18 development cases with the unchanged v5 prompt, one trial each, at most 72 calls, only by a committed authorization (lab phase 081).
2. Only this campaign saves model text, in `answers.jsonl`; a holdout case is refused. The report states that raw content was persisted. `answers.jsonl` and `review.md` are git-ignored.
3. `scripts/diagnostic_review.py sheet` writes a Portuguese sheet with all 18 answers, without the grader verdict. It never overwrites an existing sheet. `compare` needs a mark for every case and lists the disagreements in both directions.
4. Prompt, dataset, term groups, grading rules, thresholds, caps and holdout unchanged.

Use: if the grader is wrong, it changes in a later phase before the holdout is opened, and earlier scores stop being comparable. The second run of one prompt also shows how much results vary between runs. One reviewer and 18 cases: a check of the grader, not a quality claim.

## Exception to the lab storage rule
The lab live-readiness SPEC (section 6) says synthetic answers are reviewed in a temporary local view and completions are not persisted. The owner agreed on 2026-12-22 to a round that saves the answers. The exception covers this campaign only: synthetic development tickets, on the owner's machine, git-ignored. `answers.jsonl` and `review.md` are deleted after the owner closes the review; only `comparison.json` (case IDs, counts, fixed labels) is kept and committed.
