# 081 - Plain conflict rule and startup wait (Core candidate v11)

Owner reply "faz" on 2026-12-27 to: "Posso preparar essa correção, subir o teto de 1.028 para 1.092 chamadas e rodar a `p01-records-dev-v6` uma vez, com até 96 chamadas gratuitas?" Same judge and target as phase 078: 20 of 24 planned cases.

`p01-records-dev-v5`: 11 good of 17 answered, stopped at case 18. Requirements:
1. The classifier's `CONFLICT:` rule goes back to the v4 wording. The v5 wording is the likely cause of 3 false conflicts on plain questions; v3 and v4 had none. All other v10 changes stay.
2. The boundary waits up to 80 seconds for the transport to start instead of 35. Startup lists the model catalog with five keys in sequence, up to three tries of 4 seconds each, so it can legitimately take over 60 seconds. No model call exists at that point. The wait for each model call stays 35 seconds.
3. A late start has its own stop reason, `transport_start_timeout`. It still stops the run and is not retried.
4. Call cap 1,092: 828 reserved, 96 for this run, 168 kept for the holdout.
5. Campaign `p01-records-dev-v6`: 24 new tickets and records, written after the code is committed.
6. Grader v6: a denied "open", "on its way" or "in transit" is not a claim of that status, as already held for the other states. No other rule changes.
7. Invalid model JSON (HTTP 400 `json_validate_failed`) counts as a bad answer in v6 too: the owner confirmed it on 2026-12-27. Every other provider error still stops the run.
