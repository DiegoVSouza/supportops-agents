# P01 — Multi-agent orchestration

<!-- case:start -->
## The case

- **Problem.** Multi-agent triage needs a bounded loop, and framework demos rarely compare on one contract.
- **Decision.** A supervisor delegates to specialist workers with shared state and hard step limits. Every framework adapter sits behind one `TriageRunner` contract, so the choice is measured.
- **Measured.** 294 offline tests pass (`LLM_MODE=fake`). Live, with `gpt-oss-20b` and synthetic tickets: one separate question found 30 of 32 contradictions, against 9 of 32 when the classifier had to notice them. The last run of the whole agent had 18 of 24 good answers; its target was 20. **Quality is not approved.**
- **Run it.** `uv sync --locked --all-groups && uv run --locked python scripts/check_fast.py`
- **Limits.** The agent does not reliably notice when a person must take over (threats, fraud, refunds above the limit). Those tickets need human review. The sealed final test was never run.
- **Docs.** [Architecture](docs/architecture.md), [decisions](docs/decisions).
<!-- case:end -->

<!-- flow:start -->
## How it works

Generated from the same data as the diagram on the portfolio site (`projects/agents/`), so the two cannot drift.

```mermaid
flowchart LR
  contract["TriageRunner contract"]
  supervisor["Supervisor"]
  classifier["Classifier"]
  researcher["Researcher"]
  billing["Billing agent"]
  responder["Responder"]
  stop["Stop condition"]
  contract --> supervisor
  supervisor --> classifier
  classifier --> researcher
  researcher --> billing
  billing --> responder
  responder --> stop
```
<!-- flow:end -->

This project implements SupportOps ticket triage with a deterministic supervisor-worker runner and a common `TriageRunner` contract. Runtime `Ticket` and `TriageDecision` remain P01-local compatibility doubles. P01 consumes the approved P00 1.0.1 wheel in an isolated environment to export its versioned golden set; version, source commit, SHA-256, and consumer command are in `docs/harness/sources.lock.json`. The default is `LLM_MODE=fake`, with no provider call. Only the Core runner was measured with a real model, in single-use campaigns that the owner authorized one by one.

## Problem

Support triage often needs several bounded steps, but framework examples rarely show how to keep contracts, retries, approval pauses, and termination behavior comparable.

## Architecture

### Core supervisor-worker (implemented)

```mermaid
flowchart TD
  T[Ticket] --> S[Supervisor]
  S --> C[Classifier]
  C --> K[KB researcher]
  K --> B[Billing agent]
  B --> R[Responder]
  R -->|approved| D[Return response]
  R -->|needs review| R
  R -->|step limit| H[Escalate]
  C -->|risk flag| H
  B -->|approval required| H
```

### LangGraph (implemented)

```mermaid
flowchart LR
  C[Classifier] --> K[KB researcher]
  C --> B[Billing agent]
  K --> R[Responder]
  B --> R
  R -->|SQLite checkpoint and approval interrupt| H[Human review]
```

### CrewAI Flow (implemented)

```mermaid
flowchart TD
  F[Flow start: classifier] --> K[Flow listener: KB]
  K --> B[Flow listener: billing]
  B --> R[Flow listener: bounded responder]
  R --> O[Common triage result]
```

### AutoGen classic (implemented)

```mermaid
flowchart LR
  S[Supervisor] -->|WorkerRequest| A[AutoGen Core runtime]
  A --> C[Classifier worker]
  A --> K[KB worker]
  A --> B[Billing worker]
  A --> R[Responder worker]
  R --> O[Common triage result]
```

### Semantic Kernel classic (implemented)

```mermaid
flowchart LR
  S[Supervisor] --> K[Semantic Kernel]
  K --> P[Registered SupportOps plugin]
  P --> W[Injected worker client]
  W --> O[Common triage result]
```

### LlamaIndex Workflows (implemented)

```mermaid
flowchart LR
  S[StartEvent] --> C[Classifier step]
  C --> K[KB step]
  K --> B[Billing step]
  B --> R[Responder step loops to approval or limit]
  R --> E[StopEvent]
```

## Quickstart

```powershell
uv sync --group frameworks
uv run --group frameworks python scripts/check_fast.py
$env:PYTHONPATH = "src"
uv run --group frameworks python -m supportops_agents.demo
uv run --group frameworks python -m supportops_agents.comparison --output artifacts/runs/latest
```

`uv run --group frameworks python scripts/check_full.py` runs fast tests, the synthetic comparison, the offline demo, and project structure checks. Checks save command, exit code, and output in `artifacts/evidence/`.

## Results

| Runner | Status | Control-flow use case | Accuracy, tokens, cost, latency |
|---|---|---|---|
| Core | Executed | Small dependency-free supervisor loop | PENDING |
| LangGraph | Executed | Graph parallelism, retry, SQLite resume, HITL | PENDING |
| CrewAI Flow | Executed | Event-driven Flow listeners and bounded responder | PENDING |
| AutoGen classic | Executed | AutoGen Core runtime routed specialist worker messages | PENDING |
| Semantic Kernel classic | Executed | Registered kernel plugin for worker dispatch | PENDING |
| LlamaIndex Workflows | Executed | Typed workflow events and bounded responder loop | PENDING |

The generated `COMPARISON.md` exercises all 60 versioned P00 cases in fake mode and reports per-case action/category behavior and unsupported P00 semantics. It distinguishes framework-native features from orchestration supplied by P01 wrappers. This is a deterministic control-flow comparison, not agent quality. Accuracy, tokens, cost, and model latency remain `PENDING`. See [ADR-001](docs/decisions/ADR-001-framework-scope.md) for why the Microsoft successor is not silently substituted for AutoGen/Semantic Kernel.

### Live results of the Core runner

Synthetic tickets in English and Brazilian Portuguese, one trial each, `openai/gpt-oss-20b`. Each run used new tickets, so the rows are separate measurements and not a trend. The marks are from a blind AI reviewer (Claude Opus 5.6), not from a person.

| Run | Candidate | Good answers | Target | Record |
|---|---|---|---|---|
| `p01-records-dev-v7` | v12 | 20 of 24 | 20, met | [phase 083 report](artifacts/evals/live/p01-records-dev-v7/report.json) |
| `p01-records-dev-v8` | v13 | 21 of 24 | 20, met | [phase 089](.planning/phases/089-records-dev-v8/VERIFY.md) |
| `p01-records-dev-v9` | v14 | 18 of 24 | 20, **not met** | [phase 094](.planning/phases/094-records-dev-v9/VERIFY.md) |

What worked: asking about contradictions in a separate call, with room to reason.

| Same 64 new phrases, 32 with a contradiction | Found | False alarms |
|---|---|---|
| Classifier, one question for everything | 9 of 32 | 5 of 32 |
| Separate question, same model | 30 of 32 | 1 of 32 |
| Separate question, `gpt-oss-120b` | 32 of 32 | 0 of 32 |

What did not work: noticing that a person must take over. Word rules found 7 and then 6 of 12 new phrases. Adding that answer to the separate question missed 6 of 14 before the run stopped on provider refusals ([phase 095](.planning/phases/095-code-guards/VERIFY.md), [phase 097](.planning/phases/097-human-check-repeat/VERIFY.md)).

The current code (candidate v15) has the separate question, asked only in the campaigns that turn it on, and code guards for leaked instructions, currency and escalation words. The effect of the guards on whole answers is `PENDING`. A final test of 42 sealed cases exists and was never run: one missed critical case fails it, and the open weakness is in critical cases.

## Design decisions

- P01 runtime uses local `Ticket` and `TriageDecision` doubles documented in `src/supportops_agents/contracts.py`; only comparison fixture export uses the installed P00 wheel. A shared runtime install is blocked by P00's Pydantic 2.14.1 pin and CrewAI's `<2.13` constraint.
- Comparison metrics between frameworks remain `PENDING`; the five framework adapters have fake-mode contract coverage only.
- Every live call goes through an accounted boundary: a committed owner authorization, a frozen manifest, the worst cost reserved before the call, and no replay. There is no HTTP API, auth, queue or production trace in this project.
- Code decides what code can decide: which record belongs to the customer, the next step of the answer and the currency of an amount. The model classifies and writes.
- Python runtime observed: 3.13.12. Core has no third-party dependencies. Framework package versions are pinned in `uv.lock` and recorded in `docs/harness/sources.lock.json`.

## Testing

`uv run --group frameworks python scripts/check_full.py` runs the deterministic suite, synthetic comparison, local demo, and structure checks. The suite has 294 tests and makes no provider call.

## Limitations

- **Not approved for use without review.** Threats, fraud and refunds above the limit must go through a person.
- The live results are development evidence: 24 tickets per run, one trial each, synthetic, written by the same author as the agent, and marked by an AI reviewer.
- The framework comparison measures deterministic control flow. Accuracy, tokens, cost and latency by framework remain `PENDING`.
