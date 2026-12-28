# Progress

- Intake and phase 001 artifacts created before product code.
- Core supervisor-worker and local domain contract doubles implemented; fake-mode contract tests cover all six runners for approval, escalation, and step termination.
- Git audit evidence: `artifacts/evidence/git-setup.md`.
- The `frameworks` dependency group is pinned by `uv.lock`; exact versions are recorded in `docs/harness/sources.lock.json`.
- LangGraph implements parallel KB/billing, per-node retries, SQLite checkpoints, and resumable HITL for refunds above the configured threshold.
- CrewAI, AutoGen classic, Semantic Kernel classic, and LlamaIndex adapters are implemented and pass the shared synthetic golden set.
- Full gate at prior state passed: 19 tests, six runners, three local cases, comparison report, and offline demo. That smoke did not establish P00 golden coverage.

## 2026-10-15 — Phase 003 run/checkpoint identity

- LangGraph now assigns a unique checkpoint thread ID to every fresh invocation, even when the business ticket ID repeats.
- A caller-provided `resume_key` maps to a stable ticket-scoped checkpoint identity and enables resume from another runner process. In-process resume without a key targets only that runner's latest execution.
- Regression evidence first reproduced stale interrupt reuse and unsupported cross-process `resume_key`; the fixed focused test run and full fake gate are saved in `artifacts/evidence/check-fast.txt` and `artifacts/evidence/check-full.txt`.
- P00 package 1.0.1 was installed in an isolated consumer environment and exported the versioned 60-case fixture. Source commit and wheel SHA-256 are recorded in `docs/harness/sources.lock.json`.
- The isolated wheel export avoids a dependency conflict in the shared runtime environment: P00 pins Pydantic 2.14.1, while the locked CrewAI 1.15.28 requires Pydantic below 2.13. P01 runtime continues to use its local domain doubles; only the comparison fixture comes from P00's installed package.
- All six adapters executed all 60 cases in fake mode. Unsupported P00 decision fields and answer/request-info distinctions are recorded per case. Full-gate output is in `artifacts/evidence/check-full.txt`.
- Accuracy, tokens, cost, latency, and formal evaluation remain `PENDING`; fake-run step counts are control-flow observations only.

## 2026-10-26 — Phase 004 live Core evaluation

- Added optional Groq 1.7.0 support for the Core runner only. Four numbered credentials are preflighted; the client caps each of four serial calls at 256 tokens and total estimated exposure at USD 0.01. Fake mode remains the default and imports no SDK unless live is used.
- The real model first returned a JSON-mode validation error; local JSON parsing fixed the provider error. Initial real cases over-escalated routine questions; adding a general escalation threshold fixed the issue. Offline tests also found and fixed exception text leaking before the sanitization boundary.
- Final four-key live run passed: 4 steps in order, 1470 input / 655 output tokens, estimated cost USD 0.00030675. Full fake comparison gate passed across six runners.

## 2026-10-26 — Live evaluation readability cleanup

- Use a normal Path import, initialize optional client state explicitly, extract retry and artifact helpers, and replace nested mock factories with ordinary Mock instances.
- Full offline gate: PASS (26 tests and all six fake runner comparisons).
- Offline helper and static checks passed; no live calls were needed. Evidence: artifacts/evidence/code-cleanup/.

## 2026-10-26 — Live Docker acceptance

One real Core workflow passed all domain assertions with four serial calls (1470 input / 588 output tokens). The deterministic full comparison passed for all six installed runners; live acceptance covers Core only. Evidence: artifacts/evidence/live-docker/.

## 2026-10-26 — Phase 007 campaign preparation

- Added 60 synthetic Core orchestration cases with a fixed 18/42 development/holdout split, 36/24 English/Portuguese coverage, and seven required families. Dataset SHA-256: `6884c47eb34ae46b1c1a8aa94735bec871315a1ad60aaffb39dace4cf7b1259f`.
- Added code-first decision/route/order/termination grader tests and an offline dry-run. It reports pilot 24 calls, primary campaign 720, confirmation reserve 240, and 984 calls if all stages are additive; no provider, credential, or Docker access occurs.
- Campaign preparation tests: 7 passed. Fast/full gates passed with 33 tests; six framework comparisons and demo remain fake/offline. Evidence: `artifacts/evidence/live-campaign-preparation/phase-007-preparation.md`.
- Dataset/rubric review, expanded quota/spend/token/timing caps, durable lease/ledger and live runtime acceptance remain `PENDING`/`INCOMPLETE`. No Groq calls were made.
## 2026-10-26 — Phase 008 bounded campaign ledger

- Added an append-only SQLite reservation ledger, cumulative cap enforcement, cross-process OS lease, and read-only resume inspection for P01. Unknown usage retains the full original reservation; uncertain/completed trials cannot be rerun.
- Focused ledger tests: 6 passed. Fast/full fake gates passed with 40 tests and all six offline runner identities. `-S` dry-run exited 0; generation exited 2 while prerequisites remain pending. No Groq request or Docker mutation occurred.
- Groq dispatch, approved campaign limits/reviews, crash-after-dispatch recovery, lease integration, and cross-project accounting remain incomplete. Phase status: `INCOMPLETE`; evidence: `artifacts/evidence/live-campaign-ledger/`.
## 2026-10-27 — Phase 009 accounted Core boundary

- Added a project-owned single-attempt adapter at the actual Core worker loop, a pure versioned prompt/payload builder and root transport v1 framing/UTF-8 boundary. Four indexed calls, early escalation, worker order, typed diagnostics, complete 2,048/256 bounds, shutdown and no uncertain/semantic replay have deterministic coverage. The direct SDK/key/preflight path and legacy smoke CLI now deny before credentials or SDK access.
- Frozen-source binding validates project/root tracked committed inputs, exact candidate hashes, durable trial reservation, cumulative 744-call primary ceilings and prior provider receipts before any transport process. Real Git/SQLite fixtures reject staged/unstaged/untracked sources, dirty root policy, cross-ID unknown reservations beyond primary and uncertain restart. These are fixture/control results, not model calls.
- Framework registry now denies live use and disables telemetry before imports, using flags confirmed in installed CrewAI/CoreTelemetry source. The real six-runner fake comparison passed with external sockets denied and zero external attempts observed. No framework control-flow implementation changed.
- Focused checks passed 20 tests; the final locked full gate passed 60 tests and all six runner comparisons over the versioned 60-case installed-wheel fixture. Live quality metrics remain PENDING. Docker identity observations were unchanged and the root account still records the original sixteen P00 attempts, with no P01 registration or provider ledger.
- Owner execution remains disabled, approved campaigns/allocations empty and paid authorization zero. Complete durable campaign dispatch, candidate freeze, actual evidence/tool integration, preflight, reviews, holdout/generalization and promotion remain INCOMPLETE/PENDING. Batches for later dispatch must contain at most ten provider attempts; the dry-run plans two full four-call workflows per batch (maximum eight calls), without reducing total coverage.
- Evidence and commands: `artifacts/evidence/accounted-core-boundary/`. Safe next CLI is offline: `uv run --locked python scripts/run_live_campaign.py --stage pilot --dry-run`.


## 2026-10-27 — Phase 010 Core step/tool safety

- Phase 010 raised a regression showing `CoreTriageRunner` would honor a caller's six-step budget and repeatedly invoke the responder, even though the live accounted contract allows only four model calls. The Core runner now defaults to four and rejects any larger request before invoking a client.
- The actual accounted Core path now has a specific regression for a model-requested effectful tool call: the response is recorded as one terminal attempted call, no local tool is executed, the workflow closes, and a repeated worker invocation is rejected.
- Focused Core tests pass (9) and accounted Core tests pass (21). Full fast/full gates are recorded under `artifacts/evidence/core-tool-safety/`; live generation remains disabled. Existing user-modified standard gate outputs were preserved byte-for-byte.
- No KB/billing source or connector exists. A read-only tool contract proposal is documented; no evaluation facts or fixture contexts were promoted as retrieval. No external/effectful tool or campaign allocation was created. Provider billing tier and campaign/review approvals remain PENDING.

## 2026-10-27 — Phase 011 real tool source contract: proposal PASS; integration INCOMPLETE

- Source inspection reconfirmed that P01's actual Core path is fixed to four provider calls and the accounted boundary terminally rejects model-supplied `tool_calls`. No P01 KB corpus, billing connector, source identity, tenant authorization contract, or effectful executor exists. Synthetic worker contexts and golden facts remain excluded from retrieval.
- Added non-executable proposals for `search_knowledge`, `lookup_billing`, bounded Core plan dispatch, and the separate idempotency/outbox/receipt requirements for any future write tool. The proposed schemas specify trusted tenant/customer provenance, source version, ACL enforcement, typed unavailable/denied states, output bounds, timeouts and evidence IDs. They are not approved contracts or connected service paths.
- Locked offline development dry-run passed with 54 logical trials and maximum 216 provider calls; it reports `generation_authorized=false`, `provider_accessed=false`, `credentials_read=false`, paid authorization USD 0, and review status PENDING. Billing/quota evidence, dataset/rubric review, expanded campaign approval, primary/confirmation reservation and execution limits remain blockers. No request or credential was used.
- The three pre-existing modified gate outputs (`artifacts/evidence/check-fast.txt`, `artifacts/evidence/check-full.txt`, `artifacts/runs/latest/results.json`) were not run through standard scripts or staged; SHA-256 before/after values match in `artifacts/evidence/real-tool-source-contract-011/preservation.json`.
- Real retrieval, planner/tool execution and effect idempotency remain INCOMPLETE until the source owner supplies an eligible local source/version, tenant/record ACL contract, and non-customer verification environment. Live dispatch, model quality, human/independent review and promotion remain PENDING/INCOMPLETE.

## 2026-10-28 - Phase 012 synthetic dispatch

- Fixture-only bounded reads use durable reservations and receipts; unknown work is not replayed. Focused tests and the locked fake full gate passed. Real integrations and independent review remain pending. Evidence: artifacts/evidence/synthetic-dispatch-012/.

## 2026-10-28 - Phase 014 Core fixture dispatch

- The Core runner can explicitly dispatch bounded synthetic reads with a fake client and caller-provided fixture context. Four focused tests and the full fake gate (71 tests) passed; real sources, identity and live evaluation remain pending. Evidence: artifacts/evidence/core-fixture-dispatch-014/.

2026-10-29 phases023/024: second explicitly reviewed diagnostic INCOMPLETE after two calls509/134, worker_contract at kb_researcher; original and both diagnostic outcomes/reserves retained12calls. Native strict worker schemas and content-free structural diagnostics now pass full100 tests/six runners in isolated fake snapshot, preserving user output hashes. No additional live dispatch or release. Further live operation requires new explicit finite scope, preserving12 calls, validated migration and fresh candidate; quality/human/holdout/promotion pending.
2026-10-30 phase026: fixed P01 revalidation's recursive campaign-lock deadlock. Focused unittest passed 8 tests; isolated committed-source fake full gate passed 109 tests, six runner comparisons and source/docs checks, with protected standard outputs byte-identical and zero provider/generation calls. Commit `7dc0390`. The separately authorized phase025 invocation remains consumed and INCOMPLETE: no invocation marker, logical/provider reservation, or provider access. No live retry was performed; quality, human review, holdout and promotion remain pending.

2026-10-30 phase027: prepared distinct operation `local-reviewed-operation-027-v1`, with a durable entry marker, one workflow, four calls maximum and retained historical logical reservations. Focused ten tests and final isolated fake gate119 tests/six runners PASS; protected pre-existing outputs unchanged. Root guard committed separately as `80d332a`; migration remains APPLIED. No live operation dispatched yet. Candidate commit, frozen manifest and live preflight remain pending; no quality or human approval is claimed.

2026-10-30 phase027 completion: candidate `bee5c87`, manifest `8e529de`, fingerprint `d33aed1d4e3e6f1b16eb27c261bc93d9331756089b56b609716661f1eecd7c4b`. One distinct synthetic live workflow PASS: four provider attempts, 1274 input/261 output tokens, new four-call logical reserve recorded and historical12 retained. Operation consumed; no replay. Root global accounting90 attempts/31991 input/8380 output, estimated USD0.004913325; actual billed amount UNKNOWN. See phase027 VERIFY. Human/quality/promotion remain PENDING.
- 2026-11-02: the six runner features that carried only a `passes` flag now cite a 119-test fake-mode run (exit 0, `artifacts/evidence/status-reconcile/unittest-fake.txt`); `framework-quality-metrics` is recorded as PENDING.
- 2026-11-09 phase 028: built the sealed Core development runner (`scripts/campaign_observe.py`, `scripts/campaign_execution.py`, `--freeze/--execute-free/--execute-fixture` in `scripts/run_live_campaign.py`, allocation `p01-dev-v1` in `evals/live-execution.json`) with the root guard of lab phase 059. Tests first (red run saved), 144 unit tests and the fake full gate pass. Live pilot of 4 development cases stopped at trial 4 on a provider error (3 graded, 0 passed); campaign closed by the root account, no replay, no development run. `framework-quality-metrics` stays PENDING; no quality number. See `failures.md`.

- 2026-11-23 phase 029: added a fixture-only accounted bridge for all five framework runners, including ordered dispatch for LangGraph's parallel workers. Six focused tests pass; isolated fast and full fake gates passed before the last focused test was added. No provider calls or live framework allocation; quality comparison remains PENDING. See phase 029 VERIFY and `artifacts/evidence/accounted-framework-adapters-029/`.

## 2026-12-22 - Phase 071: Core candidate v2 prepared

Offline only, no provider call. Per-worker prompt, `p01-dev-v2` allocation and root admission (lab phase 077, inert template). 170 tests, guard 112, fixture run 18/18, check_fast exit 0. Live result PENDING the owner's literal go. Evidence: `artifacts/evidence/core-dev-candidate-071/`.

## 2026-12-22 - `p01-dev-v2` live development run

COMPLETE, 7 of 18 passed (66 calls, estimated USD 0.0026016). Action, escalation and stop checks all passed; failures are missing term groups (8) and wrong category (6). Development only, no quality claim. The 42 holdout cases were not sent. See phase 071 VERIFY.

## 2026-12-22 - Phase 072: Core candidate v3 prepared

Offline only. 172 tests, guard 113, fixture 18/18, check_fast exit 0. Live result PENDING the owner's go.

## 2026-12-22 - `p01-dev-v3` INCOMPLETE

Stopped after 8 of 18 by the rolling daily token limit (5 passed, 3 missing facts). Campaign closed. Check the 24-hour token window, not only the request count, before any live run. See phase 072 VERIFY.

## 2026-12-22 - Phase 073: `p01-dev-v4` prepared

Same v3 prompt and 18 cases; new token-window check. 173 tests, guard 117, check_fast exit 0. Live result PENDING the owner's go and a free token window.

Phase 073 live result: `p01-dev-v4` COMPLETE, 12 of 18 on the development split (5 missing facts, 1 wrong category; 66 calls). Campaign closed, holdout unopened, owner decides the next step. See phase 073 VERIFY.

## 2026-12-22 - Phase 074: `p01-dev-v5` prepared

Offline only. Prompt revised after v4, same 18 cases, and the observation now records which required-fact group is missing (booleans only). 176 tests, guard 118, fixture 18/18, check_fast exit 0. Live result PENDING the owner's go.

Phase 074 live result: `p01-dev-v5` COMPLETE, 11 of 18 on the development split, no improvement over v4 (12 of 18): three cases fixed, four lost. Campaign closed, holdout unopened, owner decides the next step. See phase 074 VERIFY.

## 2026-12-22 - Phase 075: `p01-diag-v1` prepared

Offline only. Same v5 prompt and 18 development cases; this campaign alone saves the answers (temporary, git-ignored) so the owner can check the grader. Lab guard 119, fixture 18/18, check_fast exit 0. Live result PENDING the owner's go.

Phase 075 live result (2026-12-23): `p01-diag-v1` COMPLETE. The grader passed 14 of 18; the owner's marks passed 5 of 18, and they agree on 7. The grader accepted 10 answers marked bad, so earlier development scores do not measure answer quality. Holdout unopened; fix the grader first. See phase 075 VERIFY.

## 2026-12-23 - Phase 076: synthetic records, task grader, prompt v6, `p01-records-dev-v1` prepared

Offline only. Read-only synthetic invoices, orders and policies feed `kb_researcher` and `billing_agent`. The task grader agrees with the owner on 16 of 18 already seen answers (10 of 10 certain marks), but accepted 10 of 14 bad answers written to probe it, so a pass still needs a second reading. 219 tests, fixture 24/24 (plumbing only). Scores of the word grader and the task grader are different tests. Holdout unopened; its rebuild plan and the live run await the owner. See phase 076 VERIFY.

Phase 076 live result (2026-12-23): `p01-records-dev-v1` COMPLETE, 24 trials, 87 calls. Owner marks: 12 of 24 good. The task grader agreed on 22 of 24 (23 after a hyphen fix). Answers with a record: 8 of 11 good; with nothing to consult: 2 of 11. Development only, holdout unopened. Next: fix the no-record answers. See phase 076 VERIFY.

## 2026-12-23 - Phase 077: answers without a record, prompt v7, `p01-records-dev-v2` prepared

Offline only. The internal ticket ID left the payload, lookups say why there is no record, and the prompt has one instruction per situation. 24 new tickets, written after the prompt was committed. 226 tests, fixture 24/24 (plumbing only). After this run the P01 ledger has room only for the holdout. Live result PENDING the owner's go. See phase 077 VERIFY.

## 2026-12-23 - `p01-records-dev-v2` result and phase 078 (Core candidate v8)

Live: 9 of 24 good by a blind Opus 5.6 reviewer that had agreed with the owner on 39 of 42 earlier answers (7 of 7 with a record, 1 of 15 without). Development result. Candidate v8 lets the code choose the responder's next step. `p01-records-dev-v3` is prepared with 24 new tickets and not run: it needs an owner decision on the call cap. See phases 077 and 078 VERIFY.

## 2026-12-23 - `p01-records-dev-v3` result and phase 079 (Core candidate v9)

Live: 18 of 24 good by the blind reviewer, target 20; the fixed grader passed 16. Development result. Candidate v9 names the reply language, says when an order was not dispatched and separates vague charge complaints. `p01-records-dev-v4` is ready with 24 new tickets. See phases 078 and 079 VERIFY.

## 2026-12-23 - `p01-records-dev-v4` result and phase 080 (Core candidate v10)

Live: INCOMPLETE, 21 of 24 trials, stopped by a provider rejection of invalid model JSON. The blind reviewer marked 17 of the 21 good; target 20 of 24 not met. Development result. Phase 080 prepares candidate v10 and `p01-records-dev-v5`, the last run the owner authorized. See phase 079 VERIFY.

Phase 080 prepared (2026-12-23): candidate v10 and 24 new tickets, 230 tests, fixture 24/24 (plumbing only). `p01-records-dev-v5` not run; free-key capacity is ready at 2026-12-24T11:34Z. See phase 080 VERIFY.

## 2026-12-27 - `p01-records-dev-v5` result

Live: INCOMPLETE, 17 of 24 trials, stopped when the local transport process did not reply in time. The blind reviewer marked 11 of the 17 good; target 20 of 24 not met. Development result. Main failure: the classifier wording of candidate v10 is the likely cause of false conflicts on 3 plain questions. No authorized run remains, and the call cap leaves 32 calls outside the holdout reserve. See phase 080 VERIFY.

Phase 081 prepared (2026-12-27): candidate v11 restores the plain conflict rule, the boundary waits up to 80 seconds for the transport to start, grader v6, and 24 new tickets for `p01-records-dev-v6` (fixture 24/24, plumbing only). See phase 081 VERIFY.

## 2026-12-27 - `p01-records-dev-v6` result

Live: INCOMPLETE, 21 of 24 trials. The blind reviewer marked 15 of the 21 good; target 20 of 24 not met. Development result. The stop was a local delay: the account guard starts 30 git processes before every call, on a machine with the CPU at 100%. No authorized run remains, and a full holdout no longer fits the 1,000-attempt limit. See phase 081 VERIFY.

## 2026-12-27 - Phase 082: code decides more (Core candidate v12)

Offline only. Code now settles the category of a named invoice or order, false and missed contradictions, and what to ask; records label dates and the receiver. On the saved outputs of v3 to v6 the next step is right in 81 of 81 (75 before), on the same tickets used to write the rules. The account guard uses 2 git processes per call instead of 30 (lab phase 088). A live run needs a new owner authorization and a higher call limit. See phase 082 VERIFY.

Phase 083 prepared (2026-12-27): 24 new tickets for `p01-records-dev-v7` with candidate v12 unchanged, call cap 1,180 (fixture 24/24, plumbing only). See phase 083 VERIFY.

## 2026-12-27 - `p01-records-dev-v7` result

Live: COMPLETE, 24 of 24 trials, 90 calls, paid USD 0. The blind reviewer marked 20 of 24 good, exactly the development target; the grader also passed 20 and agrees on 20 cases. Development result, one run, wide interval. Main gap: contradictions (1 of 3). The holdout still needs a redesign, a higher provider-attempt limit and its own authorization. See phase 083 VERIFY.

Phase 084 prepared (2026-12-27): 42 new sealed holdout cases, checked and never shown to the tuning session. Run not authorized; with the current candidate a pass is unlikely because of contradictions. See phase 084 VERIFY.

Phase 085 (2026-12-27, offline): candidate v13 finds plain contradictions by code. Wider word rules failed on new phrases (3 of 16 found, 6 of 16 false) and were dropped; other wording still depends on the model. Live effect PENDING. See phase 085 VERIFY.

Phase 086 (2026-12-27, live, 128 free calls): listing wishes found 23 of 32 contradictions against 15 for the current question, but missed three of the criteria written before the run; not adopted. The phase 085 code rules found none of the 32. See phase 086 VERIFY.

Phase 087 (2026-12-27, live, 128 paid calls through OpenRouter pinned to Groq, USD 0.0096): on 64 new phrases the second wish-list question found 15 of 32 contradictions, the same as the current question, with more wrong categories; not adopted and this line is closed. Contradictions in new wording remain a known weakness. See phase 087 VERIFY.

Phase 088 (2026-12-27, live, 64 paid calls through OpenRouter, USD 0.0137): `gpt-oss-120b` with the current question found 23 of 32 contradictions against 15 for `gpt-oss-20b`, with more false conflicts and wrong categories; it missed three criteria and the model stays. Missed contradictions in new wording are an accepted, documented weakness. See phase 088 VERIFY.

Phase 089 (2026-12-28, live, 87 paid calls through OpenRouter pinned to Groq, USD 0.0058): candidate v13 on 24 new tickets, 21 of 24 good for the blind reviewer (target 20 met) and 21 for grader v6, on different sets. The grader failed one good answer to a critical contradiction, which alone would fail the holdout gate. See phase 089 VERIFY.

Phase 090 (2026-12-28, offline): grader v7 with more words for contradictions accepted 7 of 16 new good answers, below the 85% written before; not adopted, grader v6 stays. On 20 real contradiction answers v6 accepted no bad one and rejected 2 of 9 good ones. Who decides those failures in a holdout is an open owner decision. See phase 090 VERIFY.

Phase 091 (2026-12-28, offline): the blind reviewer now decides contradiction answers that grader v6 fails only with `task_not_done`; fixed before the holdout is opened. Paid holdout package ready (root phase 099), not authorized. A pass is very unlikely with candidate v13: three critical refund contradictions must all be right. See phase 091 VERIFY.

Phase 092 (2026-12-28, live, 192 paid calls through OpenRouter, USD 0.0372): a separate contradiction question with medium reasoning found 30 of 32 contradictions with `gpt-oss-20b` (1 false) and 32 of 32 with `gpt-oss-120b` (0 false), against 9 of 32 (5 false) for the current question. Passed; the 20b version goes into the agent. See phase 092 VERIFY.

Phase 093 (2026-12-28, offline): candidate v14 asks the tested contradiction question after the classifier, one more call per ticket, only in campaigns that list it. 280 tests, exit 0; sealed check valid. Effect on whole answers PENDING. See phase 093 VERIFY.

Phase 094 (2026-12-28, live, 116 paid calls through OpenRouter, USD 0.0096): candidate v14 on 24 new tickets, 18 marked good by the reviewer, target of 20 NOT met; grader v6 passed 17. All 3 contradictions were handled, with no false conflict. New failures: one critical escalation missed and one internal instruction sent to the customer. See phase 094 VERIFY.

Phase 095 (2026-12-28, offline): candidate v15 adds code guards for leaked instructions, record currency, the noun of a missing record, box problems, messages that never arrive, and escalation. The escalation words found 7 and then 6 of 12 new phrases (10 needed), with no false escalation: kept only as a net, NOT a solution. 288 tests, exit 0. Effect on whole answers PENDING. See phase 095 VERIFY.

Phase 096 (2026-12-28, live, 6 paid calls through OpenRouter): the test of a `human` answer in the separate question stopped at the 6th of 128 calls on an HTTP 400 with an unrecorded provider code. INCOMPLETE, criteria not measured, no replay. See phase 096 VERIFY.

Phase 097 (2026-12-28, live, 57 paid calls through OpenRouter, at most USD 0.0145): the repeated `human` answer test stopped on the 4th HTTP 400 refusal, INCOMPLETE, and could no longer pass: 6 of 14 escalations missed, 3 allowed in 32. NOT adopted; the agent keeps the contradiction question alone. Recommendation: close P01 with the escalation weakness documented. See phase 097 VERIFY.

Phase 098 (2026-12-28, no model call): P01 closed with its real numbers. Quality NOT approved, holdout not used, escalation weakness documented. See `decisions.md` and the README.
