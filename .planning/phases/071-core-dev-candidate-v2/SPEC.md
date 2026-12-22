# 071 - Core candidate v2 and development campaign p01-dev-v2

Owner direction 2026-12-22 ("bora uma de desenvolvimento"): tune the Core candidate on development cases before the holdout runs. This is direction, not a live go.

## Offline diagnosis of p01-dev-v1 (content-free records; causes are hypotheses)
- 001, 011: four workers ran, responder returned `approved: false`, run ended `max_steps` (graded as escalate). The v1 prompt never says when to approve and records are never available to the Core boundary.
- 037: escalated at the classifier with the right category; the escalation reason missed a required term group. The v1 prompt does not say what the reason must contain.
- 045: provider_error on call 2, cause UNKNOWN.
- Also found offline: the classifier request already uses 1903 of the 2048-byte input bound, so the prompt cannot simply grow.

## Requirements
1. `agent/prompts/live-core.md` holds a shared head and one section per worker; `build_payload` sends head plus that worker's section only.
2. Every worker request stays within the input bound for every dataset case, including accumulated upstream state.
3. Rules come from the rubric, the v1 prompt and the development failures. No holdout case text is used.
4. `p01-dev-v2`: the 18 development cases, same order as dev-v1, one trial each, at most 72 calls, admitted only by a committed lab authorization (phase 077). Reused cases: development only, never quality evidence.
5. Dataset, graders, thresholds, holdout campaign and input/output caps unchanged.

## Disclosure
The assistant writing this candidate had read `scripts/campaign_observe.py`, which contains the holdout term groups (not the holdout case texts). The v2 holdout result must be reported with this limit.
