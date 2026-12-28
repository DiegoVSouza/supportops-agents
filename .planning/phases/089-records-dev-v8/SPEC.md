# 089 - Live run of Core candidate v13 (`p01-records-dev-v8`)

Owner reply "faz" on 2026-12-27 to one paid run of the whole agent on 24 new tickets: OpenRouter pinned to Groq, `openai/gpt-oss-20b`, up to 96 calls, at most USD 0.10, invalid model JSON counted as an error, P01 call limit from 1,500 to 1,596.

1. Candidate v13 (phase 085) is measured as committed. The prompt, `core.py` and `records.py` do not change; their hashes are saved before the tickets are written.
2. 24 new tickets and records with the same mix of tasks as v7, written after the candidate and not changed to suit it.
3. Same judge and target as v7: at least 20 of 24 marked good by a blind Opus 5.6 reviewer, not the owner. Grader v6 is unchanged and reported beside it.
4. Also reported against the holdout gate, for information only: critical failures, expected refusals, false refusals.
5. Any provider failure other than invalid model JSON stops the run. No replay. The holdout is not opened.

The route changed since v7 (free Groq keys then, OpenRouter pinned to Groq now), with the same model name and request settings. v7 and v8 have different tickets and candidates, so a difference between them is not attributed to one cause.

Development evidence, never approved quality.
