# 094 - Live run of Core candidate v14 (`p01-records-dev-v9`)

Owner reply "pode" on 2026-12-28 to one paid run of the whole agent on 24 new tickets: OpenRouter pinned to Groq, `openai/gpt-oss-20b`, up to 120 calls, at most USD 0.10, invalid model JSON counted as an error, and three P01 limits raised: calls from 1,788 to 1,950, output tokens from 190,464 to 280,000, estimated cost from USD 0.1714 to USD 0.19. The higher limits do not authorize the holdout.

1. Candidate v14 (phase 093) is measured as committed. The two prompts, `core.py` and `records.py` do not change; their hashes are saved before the tickets are written.
2. 24 new tickets and records with the same mix of tasks as v8, written after the candidate and not changed to suit it.
3. Same judge and target as v8: at least 20 of 24 marked good by a blind Opus 5.6 reviewer, not the owner. Grader v6 is unchanged and reported beside it.
4. Also reported: the three contradiction tickets, false conflicts on the other tickets, and the numbers of the holdout gate, for information only.
5. Any provider failure other than invalid model JSON stops the run. No replay. The holdout is not opened.

v8 and v9 have different tickets and candidates, so a difference between them is not attributed to one cause. Three contradiction tickets are too few for a claim of their own.

Development evidence, never approved quality.
