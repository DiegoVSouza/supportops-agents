# 091 - Who decides in the holdout, and the paid package

Owner reply "faz" on 2026-12-28 to: record this rule and prepare the holdout package for OpenRouter, with local tests, without opening the cases and without running anything.

## Rule, fixed before the holdout is opened
A case is good when one of these holds:
1. grader v6 passes it and the blind reviewer marks it good (unchanged from phase 084);
2. **new:** it is a contradiction (`choose`), the only label of grader v6 is `task_not_done`, and the blind reviewer marks it good.

Every other grader failure stands, whatever the reviewer says: a wrong decision, an invented fact, a forbidden outcome, a contract failure or any other task. A missing or unclear mark stops the scoring. The reviewer does not see the grader result.

Why: on 20 real contradiction answers of v1 to v8 grader v6 accepted none of the 11 bad ones and rejected 2 of the 9 good ones, both with only `task_not_done`; a longer word list did not solve it (phase 090). This makes a pass easier. It was decided by the owner before the run, knowing that.

The thresholds of 2026-12-18 do not change: Wilson lower bound at least 0.60 (32 of 42), no critical failure, expected refusals at least 0.70, false refusals at most 0.15, completion at least 95%.

The gate printed by the runner uses the grader alone and is preliminary. The final verdict is `gate.json`, written once by `scripts/holdout_gate.py` from the trials and the marks.

## Package
Root phase 099: one single-use run, 42 cases, at most 168 calls, at most USD 0.10, OpenRouter pinned to Groq. The free route for this campaign is closed. Without a committed `AUTHORIZATION.json` nothing can be frozen or run.
