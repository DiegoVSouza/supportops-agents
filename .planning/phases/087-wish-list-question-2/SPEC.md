# 087 - Second and last test of the wish-list question

Owner reply "1" on 2026-12-27 to: adjust the question, raise the P01 limits (attempts 1,224 to 1,352, calls 1,308 to 1,436) and run this last test once, up to 128 free calls, invalid JSON counted as an error.

Changes after phase 086: the question asks what the ticket "asks or still expects" for one item, explains `no_transaction` and skips conditions; the PT-BR code rule no longer joins the cancellation of one product with the delivery of another. The current question is unchanged.

The question has at most 190 characters. A longer one does not fit the 2,048-byte request for every sealed ticket; that one number is all that was read from the sealed set.

64 new phrases, written after this file is committed and unchanged after the freeze: 32 with a contradiction, 32 without, half PT-BR. Each carries the categories that are right for it, written before the run.

Adopt the new question only if all hold:
1. at least 80% of the contradictions found, and at least 5 more than the current question;
2. at most 2 false conflicts;
3. at most 1 more escalation than the current question;
4. at most 2 more wrong categories than the current question. This replaces "changes in at most 4 phrases", which counted changes and not errors.

Invalid model JSON (HTTP 400 `json_validate_failed`) or an output outside the contract is an error of that question: a miss for a contradiction, a false conflict for the others, and a wrong category. After an invalid JSON the transport of that group closes, so its remaining calls are not made; a phrase not asked with both questions is left out. Fewer than 48 phrases means INCOMPLETE. Any other failure stops the run. No replay.

If it fails, this line of work ends and the current question stays. Development evidence for one step, never approved quality. The question, phrases and labels have one author.

## Amendment, 2026-12-27, before any call

The free run never started. The owner replied "faz" to run this same test through OpenRouter, pinned to Groq, up to 128 paid calls and at most USD 0.10 (root phase 096). Phrases, questions, order and criteria are unchanged. The gap between groups falls from 75 s to 5 s. The wire request is the same except for `max_tokens` in place of `max_completion_tokens`, the only name the Groq endpoint lists on OpenRouter, and the `provider` routing block.

allowed_write_paths also include `scripts/openrouter_transport.py`, its test and `artifacts/evals/live/openrouter-spend.jsonl`.
