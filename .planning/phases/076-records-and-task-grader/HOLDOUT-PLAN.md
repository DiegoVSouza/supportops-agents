# How to rebuild the holdout (proposal, nothing executed)

Status: accepted and executed on 2026-12-27 in phase 084, with the change listed there. Before that: waited for the owner's decision. No holdout case or `HOLDOUT_TERMS` was opened in this phase.

Why the current one cannot be used: `p01-holdout-v1` uses the word grader, its cases have no records, the prompt changed, and the writer of prompt v2 had read its term groups (recorded in `decisions.md` on 2026-12-22).

## Proposal
1. **Freeze first.** Prompt, records code and grader are committed and frozen before anyone writes the new cases. A later change voids the holdout.
2. **Someone else writes it.** The owner, or a separate session that does not tune the prompt, writes 42 new tickets and new records. It gets the ticket families, the tool contract, the task fields read by `task_grader.load` and the SPEC criteria; not the development answers, scores or prompt.
3. **Sealed.** The files stay outside both repositories. Only the SHA-256, the case count and the count per family are committed. The session that tunes the prompt gets no path.
4. **Checked without reading.** A command prints only `valid` or `invalid` and counts: every task can be graded, no ticket repeats a development ticket.
5. **One run.** Its own authorization, one trial per case, at most 168 calls. The files are opened by the runner, not by the tuning session.
6. **The owner reviews the passes.** Fixed rules miss invented prose, so a pass counts only when the owner's review agrees. The 2026-12-18 thresholds stay unless the owner changes them.

The old 42 tickets are retired unopened. Reusing them is cheaper but weaker: they share a file with the development cases and their terms were read once.
