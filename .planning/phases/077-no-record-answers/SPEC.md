# 077 - Answers when there is nothing to consult (Core candidate v7)

Owner reply 2026-12-23: "pode", to a local phase without model calls. The live run needs its own go.

In `p01-records-dev-v1` the owner marked 8 of 11 answers good when a record existed and 2 of 11 when there was nothing to consult.

## Requirements
1. The internal ticket ID no longer reaches the model.
2. A lookup says which kind of nothing it found: the number given does not exist in the account, no number was given, or no policy matches. These are facts about the lookup, not instructions.
3. Prompt v7: the two readers keep that distinction; the responder has one short instruction per situation; asking for a number is a normal, approvable answer; no judgement on whether a charge is right.
4. Grader v2, three general rules taken from the owner's marks: an answer that ends at `max_steps` was not delivered and fails; `not_found` must say what was not found (the number, or its kind); "ID of the charge" counts as asking for the invoice. Because these rules came after the marks, agreement on those 24 no longer tests the grader.
5. New campaign `p01-records-dev-v2` with 24 new tickets and new records, written after the prompt is committed. The prompt does not change after they are written. Prepared, not run.

Unchanged: 2,048 input bound, four calls, closed campaigns and their datasets, holdout unopened.
