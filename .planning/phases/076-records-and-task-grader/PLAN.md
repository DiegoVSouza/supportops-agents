# Plan

allowed_write_paths (project): src/supportops_agents/{records.py,core.py,contracts.py,accounted_live.py}, agent/prompts/live-core.md, shared/tools/p01-synthetic-records.md, scripts/{task_grader.py,grader_check.py,campaign_execution.py,run_live_campaign.py}, evals/{live-execution.json,graders/**,datasets/records-dev-v1/**}, tests/**, docs/harness/**, this phase, artifacts/evidence/records-task-grader-076/**
allowed_write_paths (lab): scripts/harness/{live_free_account.py,test_live_free_account.py}, .planning/llm-live-readiness/phases/082-p01-records-dev/**

1. Commit SPEC with the criteria.
2. Records, contract, tests. Core passes each worker only the fields it needs; the 2,048 input bound does not change.
3. Dataset `records-dev-v1`: the 18 development tickets with new IDs plus tickets without a record.
4. Task grader with tests, then the calibration set, then one comparison with the owner's marks. A rule changed after that comparison is reported as such.
5. Prompt v6.
6. Campaign wiring, lab guard, fixture run, suites, evidence, local commits. Stop for the go.

Not touched: closed campaign folders, `campaign_observe.py`, dataset `live-v1`, pre-existing modified or untracked files. `answers.jsonl` and `review.md` are read locally and never copied or committed.
