# Verify

Status: run INCOMPLETE on 2026-12-28, and the question does NOT pass. The 4th HTTP 400 stopped the run at the 57th of 128 calls. The result was already decided: the line allows 3 missed escalations and 6 were missed. At most USD 0.01447859 of the USD 0.15 cap. No replay.

| Answer, 56 phrases counted | Found | False | From refusals |
|---|---|---|---|
| `human` | 8 of 14 | 3 | all 3 false |
| `conflict` | 13 of 14 | 3 | the 1 miss and 2 of the 3 false |

- `human` missed all 3 refunds above the limit, 2 of 4 frauds and 1 of 5 legal threats. In 4 of the 6, the model described the over-limit or unauthorized request in its own list of wishes and still answered no. None of the 6 was a refusal.
- `conflict` held on the answers it gave: 13 of 13 found, 1 false (a change of mind). This is a partial count, not a pass.
- 4 of 57 calls were refused with HTTP 400 (`hc-006`, `hc-018`, `hc-024`, `hc-057`). `hc-006` was refused in both runs. The provider sent no error code that the runner could keep, so the cause stays UNKNOWN. The contradiction question alone had no refusal in 64 calls of phase 092 with this model, nor in the calls of phase 094.
- The word rules alone found 2 of the 14 escalations, with no false one.
- Runs 096 and 097 are not added together.

Decision by the rule of the SPEC: the question in the agent does not change, and the recommendation is to close P01 with the weakness documented.

Checks before the run: 294 tests, exit 0, in 6 parallel parts; sealed check valid without details. The holdout was not opened. Calls reserved: 1,803 of 2,084; 210 stay kept for the holdout. Evidence: `artifacts/evidence/human-check-097/`, `artifacts/evals/live/p01-human-check-v2/{manifest,report}.json`, `artifacts/evals/live/openrouter-spend.jsonl`. Development evidence, not approved quality.
