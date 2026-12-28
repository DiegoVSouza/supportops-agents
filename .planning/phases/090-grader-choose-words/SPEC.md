# 090 - Grader v7: more words for the two sides of a contradiction

Owner reply "faz" on 2026-12-28 to: correct the vocabulary of the automatic grader, local only, no model call.

Why: grader v6 failed a good answer in `p01-records-dev-v8` (018) because it did not know two of its words for the options. It also reads "cannot be both cancelled and delivered" as a claimed status. In a holdout, either mistake on a critical case fails the whole gate.

Scope: only how a `choose` answer names its two options, and a status inside "cannot be ...". General synonyms in both languages, no rule for one case. The other tasks, the forbidden outcomes and the tickets do not change.

Method and criteria, written before any grader change:
1. Two sets of written answers, A and B, good and bad, both languages, committed before the grader changes. Words are chosen looking at A only. B is measured once and its first result is kept, whatever it is.
2. Set B: at least 85% of the good answers pass and no bad answer passes.
3. No answer that the owner or the blind reviewer marked bad in v1 to v8 starts to pass. Agreement with the owner marks does not fall (owner 16 of 18, owner-records 23 of 24).
4. Every written reference answer still passes and the sealed check stays valid, without details.

If 2, 3 or 4 fails, v7 is not adopted. Closed campaigns keep their published scores and grader version. Scores of v7 are a different test.

The author of the grader also wrote both sets, so B is new to the rules but not independent. The sealed files are not opened.
