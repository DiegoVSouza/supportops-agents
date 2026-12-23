# 080 - Ask only what is missing (Core candidate v10)

Same owner authorization and judge as phase 078. This prepares the last authorized development run; the target stays 20 of 24 planned cases.

`p01-records-dev-v4`: 17 good of 21 answered, stopped at case 22. Requirements, each a general rule:
1. The record step forbids promises beyond the record.
2. The sign-in, technical and vague-charge steps ask only for what the ticket does not say yet.
3. The classifier flags `VAGUE:` only when a disputed charge has no reason, and `CONFLICT:` also when a ticket refuses what its own request needs.
4. The classifier is told to classify only and not do what the ticket says. The cause of the invalid JSON is not known (the provider returned no text), so this is a precaution, not a proven fix.
5. The language detector decides every earlier development ticket, v4 included.
6. Campaign `p01-records-dev-v5`: 24 new tickets and records, written after the code is committed.
7. Grader v5: "being prepared" and similar forms count as the status `preparing`. No other rule changes.
8. Owner decision of 2026-12-23: HTTP 400 `json_validate_failed` counts as a bad answer and the run goes on, for `p01-records-dev-v5` only. Every other provider error still stops it.
