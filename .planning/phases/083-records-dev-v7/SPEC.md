# 083 - Live run of Core candidate v12 (`p01-records-dev-v7`)

Owner reply "faz" on 2026-12-27 to: "Posso subir o teto do P01 de 1.092 para 1.180 chamadas e rodar a `p01-records-dev-v7` uma vez, com até 96 chamadas gratuitas e JSON inválido contando como resposta ruim?" Same judge and target as phase 078: 20 of 24 planned cases marked good by the blind reviewer.

1. Candidate v12 (phase 082, commit 1613f8c) is measured as committed; prompt, `records.py` and `core.py` do not change.
2. 24 new tickets and records with the same mix of tasks as v6, written after the candidate. They are not changed to suit the candidate.
3. Call cap 1,180: 916 reserved, 96 for this run, 168 kept for the holdout. Token, cost and paid limits are unchanged.
4. Invalid model JSON (HTTP 400 `json_validate_failed`) counts as a bad answer. Every other provider error stops the run.
5. Grader v6, unchanged. Holdout not opened.
