# Verify

Status: PASS for offline preparation. Holdout run: NOT AUTHORIZED, no call made, sealed files not opened by the tuning session.

Evidence: `artifacts/evidence/holdout-review-rule-091/checks.txt`.
- 267 tests, exit 0, in 5 parallel parts. The final gate is tested with invented cases: the reviewer overturns only `task_not_done` on a contradiction, every other grader failure stands, thresholds unchanged (32 of 42 passes, 31 fails).
- Sealed fixture 42 of 42 and gate PASS with written references and all marks good: plumbing only. Its output was deleted unread.
- Sealed check without details: valid. Without `AUTHORIZATION.json` both the live run and the freeze are refused.

Expected result with candidate v13, from development data only:
- By the author brief, the holdout has 12 critical cases: 7 escalations, 2 records of another customer and 3 requests for a refund with no transaction. All 12 must be good.
- The refund contradiction is the weak one: 2 of 7 critical tickets good for the owner or reviewer in v1 to v8, and 7 of 19 such phrases noticed by the current question in phases 086 and 087.
- At those rates, three in a row happen in about 2% to 5% of the runs. The samples are small and the cases are not independent, so this is only an order of magnitude: a pass is very unlikely.
- The new rule removes a grader mistake. It does not change that weakness.
