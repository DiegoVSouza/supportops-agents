# Verify

Status: PASS offline for the narrow rule. The effect on answers is PENDING a live run, which needs its own owner authorization.

Evidence in `artifacts/evidence/contradiction-by-code-085/`: `check-full.txt` (243 tests and six fake runners, exit 0), the first result of each phrase group, `final-result.txt`, `replay.json`.

| Rule | Group 1 (24 / 32) | Group 2 (16 / 16) | Group 3 (16 / 16) |
|---|---|---|---|
| First word rule | 24 found, 2 false | 0 found, 3 false (new phrases) | - |
| Wide clause rule | 24, 0 | 16, 0 (after seeing them) | 3 found, 6 false (new phrases) |
| Narrow rule, kept | 11, 0 | 4, 0 | 2, 0 |

- Finding: fixed word rules do not find contradictions in new wording. The two wide versions looked perfect on the phrases they were written with and failed on the next group, so both were dropped.
- Kept rule: no false alarm in 64 similar phrases, but one of them (moving a delivery to another day) was fixed after it was seen.
- Saved classifier outputs of v1 to v7: 17 of 17 contradictions decided right, against 12 with v12 and 8 by the model alone, and no new false conflict on the other tickets. Same tickets used to write the rule, so this does not predict new ones.
- For wording the code does not know, the result still depends on the model, which flagged 8 of 17.
