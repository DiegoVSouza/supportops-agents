# Plan

allowed_write_paths (project): src/supportops_agents/{records.py,core.py,accounted_live.py}, agent/prompts/live-core.md, scripts/{task_grader.py,grader_check.py,diagnostic_review.py,campaign_execution.py,run_live_campaign.py}, evals/{live-execution.json,graders/**,datasets/records-dev-v3/**}, shared/tools/p01-synthetic-records.md, tests/**, docs/harness/**, this phase, artifacts/evidence/code-chosen-step-078/**
allowed_write_paths (lab): scripts/harness/{live_free_account.py,test_live_free_account.py}, .planning/llm-live-readiness/phases/084-p01-records-dev-v3/**

1. Close phase 077 with the result. Next step, payload, prompt, grader rules, tests. Commit.
2. New tickets, records and reference answers; campaign wiring, guard, fixture, suites. Commit.
3. Live run only within an owner decision on the calls kept for the holdout. Blind review. Repeat until 20 of 24.
