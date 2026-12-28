# Verify

Status: INCOMPLETE on 2026-12-28. The run stopped at the 6th of 128 calls, so the criteria were not measured. 5 answers, at most USD 0.00234251 of the USD 0.15 cap (the stopped call keeps its worst cost). No replay.

- The provider answered the 6th call (`hc-006`) with HTTP 400 and a code that is not `json_validate_failed`. The rule of the SPEC stops the run on any other failure.
- The request was not too large (2,997 of 3,584) and had the same schema and settings as the 5 accepted ones. The likely cause is another provider code for a model answer it could not read. This is NOT proven: the transport keeps no provider code, a gap in the runner.
- The 5 answers are too few for any conclusion. For the record: `human` right in 3 of 3 of its own phrases; `conflict` right in 1 of 2, with one false conflict on a change of mind (`hc-004`).
- The question and the phrases did not change. The agent keeps the question of phase 092.
- Checks before the run: 293 tests, exit 0, in 6 parallel parts; sealed check valid without details. The holdout was not opened.
- Calls reserved: 1,746 of 2,078. 210 stay kept for the holdout, which leaves 122: a new run of 128 needs a limit of 2,084 and its own go.

A new run also needs a rule for this failure and the provider code in the spend record. Evidence: `artifacts/evidence/human-check-096/`, `artifacts/evals/live/p01-human-check-v1/{manifest,report}.json`, `artifacts/evals/live/openrouter-spend.jsonl`.
