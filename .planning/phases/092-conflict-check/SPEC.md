# 092 - Does a separate question find the contradictions?

Owner reply "faz" on 2026-12-28 to one paid test of up to 192 calls and USD 0.25, invalid model JSON counted as an error, P01 call limit from 1,596 to 1,788.

Phases 086 to 088 changed the words of the question or the model, but kept three limits of the free tier: low reasoning, 256 output tokens and a 2,048-byte request that also asks for category, summary and risk. This test changes those limits.

| Variant | Model | Question |
|---|---|---|
| `current` | gpt-oss-20b | the classifier question as it is, read as the agent reads it (model flag or code rule) |
| `check_20b` | gpt-oss-20b | one separate question with examples, medium reasoning, 1,024 output tokens, 3,072-byte request |
| `check_120b` | gpt-oss-120b | the same separate question |

The separate question and its examples are `QUESTION` in `scripts/conflict_check.py`, committed with this file, before the phrases. Only the model's yes or no counts for the two new variants; the result with the code rules added is reported, not used.

64 new phrases, written after that commit and not changed after the freeze: 32 contradictions (16 refund with no transaction, 16 cancel and still receive) and 32 others, most of them close to a contradiction (condition, choice, change of mind, two items), half PT-BR. Each phrase is asked once per variant, in rotating order.

A new variant passes only if it finds at least 29 of 32 with at most 2 false conflicts. If both pass, the 20b is taken. Invalid JSON or an output outside the contract is a miss for a contradiction and a false conflict for the others. The result by type of contradiction is reported. Any other failure stops the run: INCOMPLETE. No replay.

If one passes, the question goes into the agent locally, one more call per ticket, and a full run needs its own go. If none passes, this work ends and the weakness stays documented.

Several changes are tested together, so a gain is not attributed to one of them. The same author wrote the question, the phrases and the labels. Development evidence for one step, never approved quality.
