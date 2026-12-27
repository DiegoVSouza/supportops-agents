# Plan

allowed_write_paths (project): scripts/{sealed_holdout.py,task_grader.py,campaign_execution.py,run_live_campaign.py,diagnostic_review.py}, src/supportops_agents/accounted_live.py, evals/{live-execution.json,datasets/holdout-v2/seal.json}, tests/**, docs/harness/**, this phase, artifacts/evidence/sealed-holdout-v2-084/**
allowed_write_paths (lab): phases 090 and 091 and the files they name.

1. Checker and author brief. 2. Separate agent writes the files. 3. Seal, wiring, tests, commit. 4. Run only with the owner's go.
