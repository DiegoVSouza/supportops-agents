# 084 - Sealed holdout `p01-holdout-v2`

Owner reply "faz tudo ai" on 2026-12-27 to a list of decisions: retire the 42 old cases unopened, have a separate Opus 5.6 agent write 42 new sealed ones with their grading data, raise the attempt limit (lab phase 090), and push after two phrases leave the unpushed history. Running the holdout needs its own go.

1. `p01-holdout-v1` is retired unopened. Its code stays only so that its tests keep running.
2. 42 new cases, 7 for each of 6 families, written by an agent that read only `AUTHOR-BRIEF.md` and does not tune the prompt.
3. Both repositories are public, so the files stay outside them. The repository holds `evals/datasets/holdout-v2/seal.json`: hashes and counts. Whoever tunes the prompt does not open the folder or the transcript of the author.
4. `scripts/sealed_holdout.py` checks the files and prints counts only. The runner loads them only when every byte matches the seal.
5. Gate: the thresholds of 2026-12-18, unchanged (`quality_gate`): at least 32 of 42, no critical failure, expected refusals, false refusals, completion.
6. Review: a grader pass counts only when a blind reviewer agrees, as in the phase 076 plan. The reviewer is the Opus 5.6 subagent the owner chose for the development runs.
7. Changed from the phase 076 plan: the candidate may still change before the run, because nobody who tunes it has seen the cases. Candidate, grader and seal are frozen together right before the run. A grader change needs a new check of the sealed files. Any look at the cases by the tuning session voids the holdout.
