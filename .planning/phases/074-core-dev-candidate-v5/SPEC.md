# 074 - Core candidate v5 and development campaign p01-dev-v5

Owner reply 2026-12-22 to "prepare a new P01 round without calling the model, and push the two commits?": "faz". Offline only; the live run needs its own literal go.

## Input: p01-dev-v4 (12 of 18; causes are hypotheses, no model text is stored)
- `facts_missing` 5: 037 and 038 (escalations: the reason may omit the risk or the human handoff), 045 (conflict not stated), 019 and 030 (the prompt said "verify it, or ask", so one half could be left out).
- `wrong_category` 1: 020, a return-policy question filed under shipping; returns had no category.

## Requirements
1. The prompt files returns under `other`, gives the escalation reason a fixed opening, asks the responder for both the record or step and the missing detail, and asks it to state a conflict. Generic support rules only; no case text.
2. The observation adds `fact_groups`: one boolean per required-fact group, no text. `facts_present`, the grader and the term groups do not change.
3. `p01-dev-v5`: same 18 development cases and order, one trial each, at most 72 calls, only by a committed authorization (lab phase 080). Development only.
4. All requests stay within the 2048 input bound. Dataset, thresholds, caps and holdout unchanged.

Limits: this is the fourth prompt tuned on the same 18 cases, so overfitting is likely and a higher score would not be a quality claim. The author read the development term groups while writing it, and some prompt wording ("Escalate to a human", "conflict") matches terms the grader looks for. The holdout cases and their term groups were not opened in this phase, but an earlier phase's author had read those term groups.
