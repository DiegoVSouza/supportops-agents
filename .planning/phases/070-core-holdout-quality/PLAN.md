# 070 PLAN
allowed_write_paths: scripts/campaign_execution.py, scripts/campaign_observe.py, scripts/run_live_campaign.py, src/supportops_agents/accounted_live.py, evals/live-execution.json, tests/test_holdout_campaign.py, tests/test_campaign_observe.py, docs/harness/decisions.md, .planning/phases/070-core-holdout-quality/**, artifacts/evidence/holdout-quality-prep/**
1. Selectable sealed campaign (`use_campaign`), holdout order, freeze, manifest stage, report with `quality_gate`.
2. Holdout term groups for the 42 cases.
3. Accounted boundary: holdout authorization joins the guard file set; execution manifest allocates the 42 ids.
4. CLI `--campaign`, stage mismatch refusal.
5. Tests, oracle and null-model reports, unit suite, check_fast.
6. Root guard branch and the 076 package (lab, separate commit).
