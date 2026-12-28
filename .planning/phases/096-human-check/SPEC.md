# 096 - Can the separate question also say when a human is needed?

Owner reply "faz" on 2026-12-28 to one paid test of up to 128 calls and USD 0.15, invalid model JSON counted as an error, P01 call limit from 1,950 to 2,078.

Word rules found 7 and then 6 of 12 new escalation phrases (phase 095). This test adds one more answer, `human`, to the separate contradiction question that passed phase 092: same model (`gpt-oss-20b`), medium reasoning and 1,024 output tokens. The request may grow from 3,072 to 3,584 bytes. The number of calls per ticket does not change.

The new question is `QUESTION` in `scripts/human_check.py`, committed with this file, before the phrases. 128 new phrases, written after that commit and not changed after the freeze, half PT-BR, each asked once:

- 32 that need a human: 8 legal threat, 8 refund above the limit, 8 fraud, 8 danger to a person or exposed data; and 32 near-misses.
- 32 contradictions (16 refund with no transaction, 16 cancel and still receive) and 32 near-misses.

It passes only if every line holds:

| Answer | On its own 64 phrases | On the other 64 |
|---|---|---|
| `human` | at least 29 of 32 found, at most 2 of 32 false | at most 3 of 64 false |
| `conflict` | at least 29 of 32 found, at most 2 of 32 false | at most 3 of 64 false |

Only the model's answers count. The word rules of phase 095 are reported beside them. Invalid JSON is an error for both answers. Any other failure stops the run: INCOMPLETE. No replay.

If it passes, the question replaces the current one in the agent, locally, and a full run needs its own go. If it fails, the current question stays, and the recommendation is to close P01 with the weakness documented.

The same author wrote the question, the phrases and the labels. Development evidence for one step, never approved quality.
