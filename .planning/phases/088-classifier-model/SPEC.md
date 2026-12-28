# 088 - Does a larger model find the contradictions?

Owner reply "faz" on 2026-12-27 to: prepare and run once a test of `openai/gpt-oss-120b` through OpenRouter, up to 64 paid calls, at most USD 0.10, P01 call limit from 1,436 to 1,500.

One variable changes: the model. The current classifier question, the 64 phrases of `wish-question-v2`, their labels, temperature 0, low reasoning, 256 output tokens, the upstream provider (Groq) and the code rules stay the same. The comparison is the "current question" column of the closed run `p01-wish-question-v2` (`gpt-oss-20b`, same day and route): 15 of 32 found, 2 false, 0 escalated, 3 wrong categories. Neither model was tuned on these phrases, and the question is older than they are.

The larger model passes only if all hold (written before the run):
1. at least 80% of the contradictions found (26 of 32);
2. at most 2 false conflicts;
3. at most 1 escalation;
4. at most 5 wrong categories.

Invalid model JSON or an output outside the contract is an error, as in phase 087, and the run goes on. Any other failure stops it: INCOMPLETE. No replay.

A pass does not change the agent. It means that a two-model runner is worth proposing to the owner, with its cost. A fail means that the weakness is documented and accepted. Development evidence for one step, never approved quality.
