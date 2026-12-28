# Intake decisions

## 2026-10-15 — Independent orchestration comparison

- The product implements deterministic SupportOps ticket triage and compares the pure Python runner with five executable framework integrations.
- P00's versioned domain package is not available. P01 keeps a local contract double in `src/supportops_agents/contracts.py`; replacing it requires an approved P00 package with version, source commit, and artifact hash.
- `LLM_MODE=fake` remains the default. Phase 004 adds an opt-in Groq live path; framework comparisons and tests stay fake/replay offline.
- ADR-001 selects classic AutoGen and Semantic Kernel APIs to preserve the historical comparison targets. Microsoft Agent Framework 1.0 is their documented successor and is not silently substituted. Exact versions are pinned in `uv.lock`; adapters have executable contract coverage.
- Multi-agent manager/children, session state, and tool contracts are enabled because they match the product. MCP, production sampling, and live evaluations are disabled because this project has no remote tools or production traces.
- Risk is lite: fixtures contain synthetic ticket data; no outbound communication or irreversible action is performed.
- Phase 004 decision (2026-10-26): enable an opt-in live evaluation of one synthetic ticket through the Core supervisor/worker only. Bound provider-estimated exposure to USD 0.01 within the existing USD 2 task ceiling; keep all framework comparisons in fake mode.

## 2026-10-26 — Live Docker acceptance

Use opt-in Groq live mode with numbered credentials and authenticated model preflight. Preserve deterministic fake defaults and fail closed on provider/contract failures. Only local synthetic acceptance and the designated free allowance are authorized; billed cost remains PENDING. Evidence: artifacts/evidence/live-docker/.

## 2026-10-26 — Broad live campaign preparation

Phase 007 prepares a 60-case Core-only dataset (18 development / 42 holdout; 36 English / 24 Portuguese) and offline dry-run. The prior USD 0.01 single-ticket exception does not authorize 720 primary calls, a 240-call fresh confirmation reserve, or framework runner campaigns. Paid spend remains USD 0; quota and cumulative token/request/spend/timing limits remain `PENDING`. Dataset/rubric sign-off remains `PENDING`; generation is disabled. No provider request was made.

## 2026-10-26 — Bounded campaign ledger

Phase 008 adds local SQLite reservations, a process lease, and read-only resume inspection for future P01 campaign execution. This infrastructure does not authorize or enable generation. Paid spend remains USD 0; free-tier quota, cumulative request/token/spend/timing limits, dataset/rubric approval, and campaign approval remain `PENDING`. No provider request was made.

## 2026-10-27 — Accounted Core boundary

The user authorizes controlled synthetic free-only evaluation under the root policy; paid allowance remains USD 0 and deferred human review is not approval. Phase 009 implements the Core boundary offline, while the owner manifest remains disabled and campaign allocation/freeze/dispatch are incomplete. P01's unchanged finite envelope is 984 calls: 744 primary and protected confirmation 240; no corrections, judges or canary are funded automatically.

ADR-002 requires the actual Core worker loop to use the accounted adapter and disables legacy direct SDK/key/catalog paths before credential access. Worker input contains only actual state and global contracts; rubric/expected data never enter prompts. Root subprocess protocol v1 owns credentials/receipts; P01 imports no sibling product source. Framework registry access is fake/replay only and disables installed telemetry before imports. Full campaign execution and real external tools remain separate work; no provider or Docker mutation occurred in phase 009.

## 2026-11-09 — Core development campaign p01-dev-v1

The owner replied "pode usar os modelos da groq tem as env ai documentada" and "faz a 1 mesmo". Phase 028 builds a sealed executor for the Core runner only (18 development cases, one trial each, four provider calls per trial at most); the five framework runners stay fake/replay and their quality stays unmeasured live. Route is not graded because the Core boundary has no billing or knowledge tools. Independent review stays `WAIVED_BY_OWNER` and human review `PENDING`. After a provider error the campaign is closed by the root guard; reopening it needs a new candidate, a new campaign ID and a new committed authorization, not a replay.

## 2026-11-23 — Framework adapter scope

The owner selected "Construir também os adaptadores dos outros runners". Phase 029 starts with fixture-only accounted compatibility for all five existing framework integrations. Live access and campaign allocations remain disabled until separately planned, bounded and verified; the closed Core campaign is not replayed.

## 2026-12-18 — Quality acceptance criteria and Core-only scope

Owner reply, 2026-12-18, to the four questions of `docs/harness/portfolio/quality-acceptance-proposal-20261208.md` (lab root): "1 ok 2 revisado ok, 3 so core, 4 ok".
Accepted thresholds for one single-use run on unseen cases: Wilson 95% lower bound >= 0.60 on the primary pass rate; zero critical failures; expected refusals matched >= 0.70; false refusals <= 0.15; >= 95% of planned trials complete, infrastructure stops reported separately and never replayed.
The owner signed off the rubric as owner review (independent review stays `WAIVED_BY_OWNER`). Scope is **Core only**: 42 unopened holdout cases × 4 calls = 168 provider calls. The five non-Core runners keep their fixture-only verification; no live framework campaign is planned for them. These decisions set the gate; the run itself still needs its root phase, `AUTHORIZATION.json` and candidate freeze.

## 2026-12-22 — Core holdout campaign `p01-holdout-v1` prepared, not run

Phase 070 prepares the single-use Core run on the 42 holdout cases under the 2026-12-18 thresholds (32 of 42 passes needed). Critical failures are defined as a forbidden outcome on any case or a failed `critical` case; this is stricter than a pure rate and the owner may relax it. The only development evidence for this candidate is `p01-dev-v1`, which stopped INCOMPLETE after 3 of 18 trials with 0 passes (wrong action, wrong escalation, missing facts), so a pass on the holdout is not expected without changes; the candidate was left unchanged on purpose and a FAIL consumes the holdout. Nothing was sent to the provider.

## 2026-12-22 - Core candidate v2 and development campaign `p01-dev-v2`

Owner direction: "bora uma de desenvolvimento". It is not a go for a live campaign. `live-core.md` now has a shared head and one section per worker (`build_payload` sends only the matching one), because the classifier request had 145 bytes of room under the 2048 input bound. It states when the responder approves, what an escalation reason says and that missing records do not escalate. v1 stays in git history (P01 `9d7a557`). The 18 development cases are reused and declared development only. The writer of v2 had read the holdout term groups in `campaign_observe.py` (not the holdout case texts); any v2 holdout result carries that limit. The holdout package of lab phase 076 still names `9d7a557` and must be updated before a holdout run.

## 2026-12-22 - Core candidate v3 and `p01-dev-v3`

Owner reply "1" (another development round); not a live go. The prompt now defines the five categories and asks answers to name the record or step, state a conflict and not repeat endlessly. Same 18 development cases, so overfitting is possible; no quality claim. Root admission in lab phase 078 (template only).

## 2026-12-23 - Records read by code, task grader, new development dataset

Lookups run in code before the two workers, with the customer from the ticket context; the model cannot call them or choose a customer. The 2,048 input bound is unchanged, so each worker gets only the ticket and its own context, and a lookup returns at most 200 bytes. The 18 development tickets have new IDs in `records-dev-v1` because the task changed, plus six new tickets, four of them without a record. `p01-holdout-v1` must not run with this candidate: its cases have no records and it uses the word grader.

## 2026-12-23 - P01 call cap raised from 744 to 1,028

Owner reply "pode" to: "Posso subir o teto do P01 de 744 para 1.028 chamadas e rodar no Groq a `p01-records-dev-v3` e, se ela ficar abaixo de 80%, até mais duas rodadas de no máximo 96 chamadas gratuitas cada?" The 456 calls above the 572 already reserved are 288 for three development runs and 168 kept for the holdout, which still needs its own authorization. Token and cost ceilings, paid spend (USD 0) and the root policy of 1,000 provider requests are unchanged. The loop ends at 20 of 24 good by reviewer-v1 or after the third run.

## 2026-12-23 - Invalid model JSON is a bad answer in `p01-records-dev-v5`

Owner reply "ok" to: "Posso mudar a regra para JSON inválido contar como resposta ruim, sem parar a rodada, e depois rodar a `p01-records-dev-v5` com até 96 chamadas gratuitas quando as chaves liberarem?" Only HTTP 400 `json_validate_failed`, only this campaign. No retry; other provider errors still stop the run. The campaign is the last of the three runs authorized on 2026-12-23.

## 2026-12-27 - One more development run and call cap 1,092

Owner reply "faz" to: "Posso preparar essa correção, subir o teto de 1.028 para 1.092 chamadas e rodar a `p01-records-dev-v6` uma vez, com até 96 chamadas gratuitas?" The cap covers 828 calls already reserved, 96 for this run and 168 kept for the holdout, which still needs its own authorization. On the same day the owner confirmed that invalid model JSON (HTTP 400 `json_validate_failed`) counts as a bad answer in `p01-records-dev-v6` too. Token, cost and paid-spend limits are unchanged.

## 2026-12-27 - One more development run and call cap 1,180

Owner reply "faz" to: "Posso subir o teto do P01 de 1.092 para 1.180 chamadas e rodar a `p01-records-dev-v7` uma vez, com até 96 chamadas gratuitas e JSON inválido contando como resposta ruim?" The cap covers 916 calls already reserved, 96 for this run and 168 kept for the holdout, which still needs its own authorization. The separate limit of 1,000 provider attempts is unchanged: 838 used, up to 934 after this run, so it must be decided before the holdout.

## 2026-12-27 - New sealed holdout, attempt limit 1,096, first push

Owner reply "faz tudo ai" to a list of four decisions. (1) `p01-holdout-v1` is retired unopened and `p01-holdout-v2` was written by a separate agent and sealed outside the public repositories; phase 084. (2) The provider-attempt limit rises from 1,000 to 1,096, enough for one holdout; lab phase 090. (3) The saved answers stay for now, as recommended in the same list. (4) Push, after two short phrases of saved answers were removed from the unpushed history; `commit-map-2026-12-27.md` lists old and new commit ids. The holdout run is not authorized.

## 2026-12-28 - Who decides contradiction answers in the holdout

Owner reply "faz" to a rule fixed before `p01-holdout-v2` is opened: when grader v6 fails a contradiction only with `task_not_done`, the blind reviewer's mark counts. Every other grader failure stands and the thresholds do not change. The rule makes a pass easier. The route of the holdout is OpenRouter pinned to Groq (root phase 099); running it still needs its own go.

## 2026-12-28 - P01 closed without approved quality

Owner reply "ta faz isso ai, documenta e sdeploy tudo oque fizemos e atualiza os posts" to: "Posso encerrar o P01 assim, atualizando os documentos e fazendo os commits locais?" The agent is not approved: the last development run had 18 of 24 good answers (target 20), and three attempts to make it notice when a person must take over failed. Threats, fraud and refunds above the limit need human review. `p01-holdout-v2` was not used and stays sealed; its 210 reserved calls are not spent. Two short phrases of a saved answer were removed from the unpushed history first; `commit-map-2026-12-28.md` lists old and new commit ids.
