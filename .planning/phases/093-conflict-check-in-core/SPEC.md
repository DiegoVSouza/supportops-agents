# 093 - Core candidate v14: the separate contradiction question in the agent

Part of the owner reply "faz" on 2026-12-28: if the test of phase 092 passed, the question goes into the agent, one more call per ticket. Local only, no provider call here.

1. With records, after the classifier and only when it does not escalate, the agent asks the separate question of phase 092. Its yes or no replaces the CONFLICT flag of the classifier and the word rules of phase 085. ENDLESS stays with the classifier.
2. The question is the tested one, byte for byte, now in `agent/prompts/conflict-check.md`; same model (20b), medium reasoning, 1,024 output tokens, 3,072-byte request, same strict output.
3. It is not a worker: the four workers, their order and `max_steps` do not change. The result is written in the classifier step of the trace. A trial has at most 5 provider calls.
4. Opt-in by campaign (`CHECKED_CAMPAIGNS`), because the free route cannot send a request of this size. Without it, the old behaviour stays exactly as it was.
5. An invalid answer to the question fails the trial like an invalid worker answer. The agent does not fall back silently.
6. The sealed check also proves that this request fits every sealed ticket.
7. The holdout package goes from 168 to 210 calls. It is still not authorized, and the P01 call limit (1,788) does not cover it: both need the owner.

Live effect on whole answers: PENDING, needs a full run with its own go.
