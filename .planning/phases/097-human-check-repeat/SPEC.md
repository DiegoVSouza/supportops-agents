# 097 - The human answer test again, from the start

Owner reply "faz" on 2026-12-28: run the incomplete test of phase 096 from the start, once, as `p01-human-check-v2`: up to 128 paid calls and USD 0.15, up to 3 HTTP 400 refusals counted as errors, P01 call limit from 2,078 to 2,084.

- The question, the 128 phrases, the model, the settings and every pass line are those of phase 096. Nothing was changed after its 5 answers, which are not reused.
- Any HTTP 400 for a call, invalid model JSON included, is an error for both answers of that phrase, without repeating the call. The 4th one stops the run. Any other failure stops it at once: INCOMPLETE. No replay.
- The spend record now keeps the provider's error code, only when it is a plain identifier. It never keeps text of the customer or the model.

If it passes, the question replaces the current one in the agent, locally, and a full run needs its own go. If it fails, the current question stays, and the recommendation is to close P01 with the weakness documented.
