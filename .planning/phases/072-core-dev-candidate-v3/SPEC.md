# 072 - Core candidate v3 and development campaign p01-dev-v3

Owner reply 2026-12-22 to the options after `p01-dev-v2`: "1" (another development round). Offline preparation only; the live run needs its own literal go.

## Input: p01-dev-v2 (7 of 18; causes are hypotheses, no model text is stored)
- `wrong_category` 6: the prompt did not define the categories (003, 010, 020, 029, 030, 053).
- `facts_missing` 8 (003, 011, 021, 030, 037, 038, 045, 053): short answers may not name the record, step, conflict or human handoff the case needs.

## Requirements
1. Define the five categories and ask answers to name the record or step, state a conflict, and decline repetition. Generic support rules only; no case text.
2. All worker requests stay within the 2048 input bound.
3. `p01-dev-v3`: same 18 development cases and order, one trial each, at most 72 calls, only by a committed authorization (lab phase 078). Development only.
4. Dataset, graders, thresholds, caps and holdout unchanged.

Limits: tuning on 18 reused cases can overfit them; the writer had read the holdout term groups.
