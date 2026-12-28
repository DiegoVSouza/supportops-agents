# Verify

Status: grader v7 NOT adopted. Criterion 2 failed. Grader v6 stays, byte for byte. No provider call; published scores did not change; the sealed files were not opened (check without details: valid).

| Written answers to contradictions | Grader v6 | Grader v7 |
|---|---|---|
| Set A (words chosen from it), good answers accepted | 1 of 16 | 15 of 16 |
| Set B (measured once), good answers accepted | 2 of 16 | 7 of 16 |
| Bad answers accepted, A and B | 0 of 24 | 0 of 24 |

| Criterion, written before the change | Result |
|---|---|
| Set B: at least 85% of the good answers accepted | FAIL: 44% |
| Set B: no bad answer accepted | PASS |
| Saved answers of v1 to v8: no bad answer newly accepted, owner agreement not lower | PASS: 179 answers, only `p01-rc8-018` changed, from wrongly failed to passed |
| References pass and the sealed check is valid | PASS |

- Words chosen from one set did not cover other words for the same meaning. A longer list would only move the gap: adding the words of set B now would be fitting the rule to the answers.
- On the 20 real contradiction answers of v1 to v8, grader v6 accepted none of the 11 bad ones and rejected 2 of the 9 good ones (`p01-rc3-018`, `p01-rc8-018`), both only with `task_not_done`. Its pass can be trusted there; its failure needs a second look.
- The written sets are harder than real answers: they were made to vary the words.
- Limit of the method: one author wrote the grader and both sets.

Open decision for the owner, before the holdout is opened: who decides when grader v6 fails a contradiction answer only with `task_not_done`. Without a rule, one such mistake on a critical case fails the whole gate.

Evidence in `artifacts/evidence/grader-choose-words-090/`: first results of both graders, verdicts on the saved answers (labels only), `v7-not-adopted.patch` and `checks.txt` (full suite with v6, exit 0).
