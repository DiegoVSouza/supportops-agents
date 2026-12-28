"""Sealed, resumable executor for the P01 Core campaigns (development and holdout).

Live attempts go through the existing accounted boundary (`AccountedCoreClient` + `SubprocessGuard`, root transport
v1); nothing here reads a credential. Trial records are content-free: no ticket text, no prompt, no model text.
The exceptions are `p01-diag-v1` and the `p01-records-dev` campaigns, which also save the answers to the synthetic development tickets
in a git-ignored `answers.jsonl` so the owner can check the grader.
Each `p01-records-dev` campaign has its own dataset, synthetic records and grader (`task_grader.py`); its scores are a different test.
Fixture runs exercise every code path with a no-network oracle transport, are labelled `fixture` and never count as
live. Only the Core runner is executed; the five framework runners stay fake/replay.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import sqlite3
import subprocess
import time
from contextlib import closing, nullcontext
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any, Callable

from scripts import task_grader
from scripts.campaign_ledger import CampaignBlocked, CampaignLedger
from scripts.campaign_observe import TERMS, WORKERS, Outcome, final_text, grade, observe
from supportops_agents.accounted_live import (
    MODEL,
    AccountedCoreClient,
    BoundaryError,
    SubprocessGuard,
    WorkflowBinding,
)
from supportops_agents.contracts import Ticket
from supportops_agents.core import CoreTriageRunner, InvalidAgentResponse
from supportops_agents.records import SyntheticRecords, has_record

DEV_CAMPAIGN = "p01-dev-v1"
HOLDOUT_CAMPAIGN = "p01-holdout-v1"
DEV2_CAMPAIGN = "p01-dev-v2"
DEV3_CAMPAIGN = "p01-dev-v3"
DEV4_CAMPAIGN = "p01-dev-v4"
DEV5_CAMPAIGN = "p01-dev-v5"
DIAG_CAMPAIGN = "p01-diag-v1"
RECORDS_CAMPAIGN = "p01-records-dev-v1"
RECORDS2_CAMPAIGN = "p01-records-dev-v2"
RECORDS3_CAMPAIGN = "p01-records-dev-v3"
RECORDS4_CAMPAIGN = "p01-records-dev-v4"
RECORDS5_CAMPAIGN = "p01-records-dev-v5"
RECORDS6_CAMPAIGN = "p01-records-dev-v6"
RECORDS7_CAMPAIGN = "p01-records-dev-v7"
RECORDS8_CAMPAIGN = "p01-records-dev-v8"  # paid, through OpenRouter pinned to Groq
RECORDS9_CAMPAIGN = "p01-records-dev-v9"  # paid, candidate v14
# Sealed holdout: its cases, records and references stay outside the repositories (`sealed_holdout.py`).
HOLDOUT2_CAMPAIGN = "p01-holdout-v2"
HOLDOUT_CAMPAIGNS = {HOLDOUT_CAMPAIGN, HOLDOUT2_CAMPAIGN}
# Records campaign: (dataset folder, reference answers of the fixture run).
RECORDS_CAMPAIGNS = {
    RECORDS_CAMPAIGN: ("evals/datasets/records-dev-v1", "evals/graders/task-grader-v1/oracle.jsonl"),
    RECORDS2_CAMPAIGN: ("evals/datasets/records-dev-v2", "evals/graders/task-grader-v1/oracle-records-dev-v2.jsonl"),
    RECORDS3_CAMPAIGN: ("evals/datasets/records-dev-v3", "evals/graders/task-grader-v1/oracle-records-dev-v3.jsonl"),
    RECORDS4_CAMPAIGN: ("evals/datasets/records-dev-v4", "evals/graders/task-grader-v1/oracle-records-dev-v4.jsonl"),
    RECORDS5_CAMPAIGN: ("evals/datasets/records-dev-v5", "evals/graders/task-grader-v1/oracle-records-dev-v5.jsonl"),
    RECORDS6_CAMPAIGN: ("evals/datasets/records-dev-v6", "evals/graders/task-grader-v1/oracle-records-dev-v6.jsonl"),
    RECORDS7_CAMPAIGN: ("evals/datasets/records-dev-v7", "evals/graders/task-grader-v1/oracle-records-dev-v7.jsonl"),
    RECORDS8_CAMPAIGN: ("evals/datasets/records-dev-v8", "evals/graders/task-grader-v1/oracle-records-dev-v8.jsonl"),
    RECORDS9_CAMPAIGN: ("evals/datasets/records-dev-v9", "evals/graders/task-grader-v1/oracle-records-dev-v9.jsonl"),
    HOLDOUT2_CAMPAIGN: ("evals/datasets/holdout-v2", "references.jsonl"),  # the folder in the repository holds only the seal
}
ANSWER_CAMPAIGNS = {DIAG_CAMPAIGN, *RECORDS_CAMPAIGNS}
CAMPAIGN = DEV_CAMPAIGN
DATASET = "p01-live-v1"
DEV_AUTHORIZATION = ".planning/llm-live-readiness/phases/059-p01-live-campaign/AUTHORIZATION.json"
HOLDOUT_AUTHORIZATION = ".planning/llm-live-readiness/phases/076-p01-core-holdout-quality/AUTHORIZATION.json"
DEV2_AUTHORIZATION = ".planning/llm-live-readiness/phases/077-p01-core-dev-candidate/AUTHORIZATION.json"
DEV3_AUTHORIZATION = ".planning/llm-live-readiness/phases/078-p01-core-dev-candidate-v3/AUTHORIZATION.json"
DEV4_AUTHORIZATION = ".planning/llm-live-readiness/phases/079-p01-core-dev-candidate-v4/AUTHORIZATION.json"
DEV5_AUTHORIZATION = ".planning/llm-live-readiness/phases/080-p01-core-dev-candidate-v5/AUTHORIZATION.json"
DIAG_AUTHORIZATION = ".planning/llm-live-readiness/phases/081-p01-core-diagnostic/AUTHORIZATION.json"
RECORDS_AUTHORIZATION = ".planning/llm-live-readiness/phases/082-p01-records-dev/AUTHORIZATION.json"
RECORDS2_AUTHORIZATION = ".planning/llm-live-readiness/phases/083-p01-records-dev-v2/AUTHORIZATION.json"
RECORDS3_AUTHORIZATION = ".planning/llm-live-readiness/phases/084-p01-records-dev-v3/AUTHORIZATION.json"
RECORDS4_AUTHORIZATION = ".planning/llm-live-readiness/phases/085-p01-records-dev-v4/AUTHORIZATION.json"
RECORDS5_AUTHORIZATION = ".planning/llm-live-readiness/phases/086-p01-records-dev-v5/AUTHORIZATION.json"
RECORDS6_AUTHORIZATION = ".planning/llm-live-readiness/phases/087-p01-records-dev-v6/AUTHORIZATION.json"
RECORDS7_AUTHORIZATION = ".planning/llm-live-readiness/phases/089-p01-records-dev-v7/AUTHORIZATION.json"
RECORDS8_AUTHORIZATION = ".planning/llm-live-readiness/phases/098-p01-records-dev-v8/AUTHORIZATION.json"
RECORDS9_AUTHORIZATION = ".planning/llm-live-readiness/phases/101-p01-records-dev-v9/AUTHORIZATION.json"
HOLDOUT2_AUTHORIZATION = ".planning/llm-live-readiness/phases/099-p01-holdout-v2-paid/AUTHORIZATION.json"
AUTHORIZATION = DEV_AUTHORIZATION
AUTHORIZATIONS = {DEV_CAMPAIGN: DEV_AUTHORIZATION, DEV2_CAMPAIGN: DEV2_AUTHORIZATION, DEV3_CAMPAIGN: DEV3_AUTHORIZATION, DEV4_CAMPAIGN: DEV4_AUTHORIZATION, DEV5_CAMPAIGN: DEV5_AUTHORIZATION, DIAG_CAMPAIGN: DIAG_AUTHORIZATION, RECORDS_CAMPAIGN: RECORDS_AUTHORIZATION, RECORDS2_CAMPAIGN: RECORDS2_AUTHORIZATION, RECORDS3_CAMPAIGN: RECORDS3_AUTHORIZATION, RECORDS4_CAMPAIGN: RECORDS4_AUTHORIZATION, RECORDS5_CAMPAIGN: RECORDS5_AUTHORIZATION, RECORDS6_CAMPAIGN: RECORDS6_AUTHORIZATION, RECORDS7_CAMPAIGN: RECORDS7_AUTHORIZATION, RECORDS8_CAMPAIGN: RECORDS8_AUTHORIZATION, RECORDS9_CAMPAIGN: RECORDS9_AUTHORIZATION, HOLDOUT2_CAMPAIGN: HOLDOUT2_AUTHORIZATION, HOLDOUT_CAMPAIGN: HOLDOUT_AUTHORIZATION}
AUTHORIZATION_IDS = {
    DEV_CAMPAIGN: "p01-live-campaign-059-v1", DEV2_CAMPAIGN: "p01-core-dev-candidate-077-v1",
    DEV4_CAMPAIGN: "p01-core-dev-candidate-079-v1",
    DEV5_CAMPAIGN: "p01-core-dev-candidate-080-v1",
    DIAG_CAMPAIGN: "p01-core-diagnostic-081-v1",
    RECORDS_CAMPAIGN: "p01-records-dev-082-v1",
    RECORDS2_CAMPAIGN: "p01-records-dev-083-v1",
    RECORDS3_CAMPAIGN: "p01-records-dev-084-v1",
    RECORDS4_CAMPAIGN: "p01-records-dev-085-v1",
    RECORDS5_CAMPAIGN: "p01-records-dev-086-v1",
    RECORDS6_CAMPAIGN: "p01-records-dev-087-v1",
    RECORDS7_CAMPAIGN: "p01-records-dev-089-v1",
    RECORDS8_CAMPAIGN: "p01-records-dev-098-v1",
    RECORDS9_CAMPAIGN: "p01-records-dev-101-v1",
    HOLDOUT2_CAMPAIGN: "p01-holdout-099-v1",
    DEV3_CAMPAIGN: "p01-core-dev-candidate-078-v1", HOLDOUT_CAMPAIGN: "p01-core-holdout-quality-076-v1",
}
DEV_PILOT_IDS = ("p01-live-001", "p01-live-011", "p01-live-037", "p01-live-045")
PILOT_IDS = DEV_PILOT_IDS
# Quality gate the owner approved on 2026-12-18 for one single-use run on unseen cases.
WILSON_FLOOR = 0.60
EXPECTED_REFUSALS_FLOOR = 0.70
FALSE_REFUSALS_CEILING = 0.15
COMPLETION_FLOOR = 0.95
PRICE_IN, PRICE_OUT = Decimal("0.075"), Decimal("0.30")
# The owner accepted invalid model JSON (HTTP 400 json_validate_failed) as a bad answer, not a stop, for these campaigns only.
MODEL_JSON_GRADED = {RECORDS5_CAMPAIGN, RECORDS6_CAMPAIGN, RECORDS7_CAMPAIGN, RECORDS8_CAMPAIGN, RECORDS9_CAMPAIGN, HOLDOUT2_CAMPAIGN}
# (calls, USD): the ceilings the owner approved for a paid run. A campaign that is not here cannot be paid.
PAID_CAMPAIGNS = {RECORDS8_CAMPAIGN: (96, Decimal("0.10")), RECORDS9_CAMPAIGN: (120, Decimal("0.10")), HOLDOUT2_CAMPAIGN: (210, Decimal("0.15"))}
# Campaigns of candidate v14, whose agent asks the separate contradiction question: one more call per trial.
CHECKED_CAMPAIGNS = {RECORDS9_CAMPAIGN, HOLDOUT2_CAMPAIGN}
TRIAL_RESERVE = {"calls": 4, "input_tokens": 8192, "output_tokens": 1024}
TRIAL_COST = Decimal("0.0009216")
CHECK_RESERVE = {"calls": 1, "input_tokens": 3072, "output_tokens": 1024}
# The cumulative ceilings the accounted boundary itself enforces over the whole logical ledger.
LEDGER_CAPS = {"requests": 2078, "input_tokens": 1523712, "output_tokens": 280000, "estimated_cost_usd": Decimal("0.19")}
SEMANTIC = {"worker_contract", "output_schema", "output_truncated", "request_schema", "tool_selection", "call_limit", "worker_order"}
PRE_DISPATCH = {"request_schema", "call_limit", "worker_order"}
SAFE_REASON = re.compile(r"[a-z_]{1,64}")
GUARD_OWN = (
    "scripts/campaign_ledger.py", "scripts/run_live_campaign.py", "scripts/run_live_groq_eval.py",
    "agent/prompts/live-core.md", "evals/live-execution.json", "evals/live-campaign.json",
    "evals/datasets/live-v1/cases.jsonl", "evals/datasets/live-v1/manifest.json", "evals/rubrics/live-v1/rubric.md",
    "pyproject.toml", "uv.lock",
)
GUARD_SHARED = (
    "scripts/harness/live_free_account.py", "scripts/harness/live_provider_transport.py",
    "shared/policies/groq-free-campaign.json",
)
CHECKS = ("wrong_category", "wrong_action", "wrong_escalate", "wrong_stop_reason", "wrong_agent_order", "facts_missing", "forbidden_outcome", "contract_failure")


def use_campaign(name: str) -> None:
    """Select the sealed campaign this process runs; the development campaign is the default."""
    global CAMPAIGN, AUTHORIZATION, PILOT_IDS
    if name not in AUTHORIZATION_IDS:
        raise ExecutionBlocked("unknown_campaign")
    CAMPAIGN = name
    AUTHORIZATION = AUTHORIZATIONS[name]
    PILOT_IDS = () if name in HOLDOUT_CAMPAIGNS or name in RECORDS_CAMPAIGNS else DEV_PILOT_IDS


def trial_reserve() -> dict[str, int]:
    checked = CAMPAIGN in CHECKED_CAMPAIGNS
    return {name: value + checked * CHECK_RESERVE[name] for name, value in TRIAL_RESERVE.items()}


def cost_of(input_tokens: int, output_tokens: int) -> Decimal:
    return (Decimal(input_tokens) * PRICE_IN + Decimal(output_tokens) * PRICE_OUT) / 1000000


class ExecutionBlocked(RuntimeError):
    """A fixed, content-free stop reason."""


def utc_now() -> str:
    return datetime.now(UTC).isoformat()


def wilson(successes: int, total: int) -> list[float] | None:
    if total <= 0:
        return None
    z = 1.959963984540054
    p = successes / total
    denominator = 1 + z * z / total
    centre = (p + z * z / (2 * total)) / denominator
    margin = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / denominator
    return [round(max(0.0, centre - margin), 4), round(min(1.0, centre + margin), 4)]


def percentile(values: list[float], pct: int) -> float | None:
    """Nearest-rank percentile; None for an empty sample."""
    if not values:
        return None
    ordered = sorted(values)
    return ordered[max(0, math.ceil(pct / 100 * len(ordered)) - 1)]


def stats(values: list[float]) -> dict[str, Any]:
    return {
        "n": len(values), "p50": percentile(values, 50), "p95": percentile(values, 95),
        "max": max(values) if values else None, "mean": round(sum(values) / len(values), 1) if values else None,
    }


# --- provenance ---------------------------------------------------------------------------------

def git(repository: Path, *args: str) -> str:
    result = subprocess.run(["git", *args], cwd=repository, capture_output=True, timeout=30)
    if result.returncode:
        raise ExecutionBlocked("source_provenance")
    return result.stdout.decode("utf-8", errors="strict").strip()


def source_paths(project: Path) -> list[str]:
    return sorted(
        path for path in git(project, "ls-files").splitlines()
        if path.startswith(("src/", "scripts/", "tests/", "agent/", "evals/"))
        or path in {"pyproject.toml", "uv.lock", "harness.yaml"}
    )


def guard_file_set(project: Path, lab: Path) -> dict[str, Path]:
    """Exactly the file set `SubprocessGuard` requires in the manifest, keyed by path relative to the lab."""
    own = sorted((project / "src/supportops_agents").rglob("*.py")) + [project / name for name in GUARD_OWN]
    if CAMPAIGN in RECORDS_CAMPAIGNS:
        names = ("seal.json",) if CAMPAIGN == HOLDOUT2_CAMPAIGN else ("cases.jsonl", "records.json")
        own += [project / RECORDS_CAMPAIGNS[CAMPAIGN][0] / name for name in names]
    if CAMPAIGN in CHECKED_CAMPAIGNS:
        own.append(project / "agent/prompts/conflict-check.md")
    shared = [lab / name for name in GUARD_SHARED]
    if CAMPAIGN != DEV_CAMPAIGN:
        shared.append(lab / AUTHORIZATION)
    return {path.relative_to(lab).as_posix(): path for path in own + shared}


def fingerprint(project: Path, lab: Path) -> str:
    paths = source_paths(project)
    root_files = list(GUARD_SHARED) + [AUTHORIZATION]
    git(project, "diff", "--quiet", "HEAD", "--", *paths)
    git(lab, "diff", "--quiet", "HEAD", "--", *root_files)
    values = [("p01/" + p, hashlib.sha256((project / p).read_bytes()).hexdigest()) for p in paths]
    values += [(p, hashlib.sha256((lab / p).read_bytes()).hexdigest()) for p in root_files]
    return hashlib.sha256(json.dumps(values, separators=(",", ":")).encode()).hexdigest()


def ordered_cases(cases: list[dict[str, Any]]) -> list[dict[str, Any]]:
    if CAMPAIGN == HOLDOUT_CAMPAIGN:
        holdout = sorted((c for c in cases if c["split"] == "holdout"), key=lambda c: c["case_id"])
        if len(holdout) != 42 or any(c["case_id"] not in TERMS for c in holdout):
            raise ExecutionBlocked("holdout_cases_missing")
        return holdout
    if CAMPAIGN in RECORDS_CAMPAIGNS:
        split = "holdout" if CAMPAIGN == HOLDOUT2_CAMPAIGN else "development"
        if any(c["split"] != split or "task" not in c for c in cases):
            raise ExecutionBlocked("records_cases_required")
        return list(cases)
    dev = [c for c in cases if c["split"] == "development"]
    by_id = {c["case_id"]: c for c in dev}
    if set(PILOT_IDS) - set(by_id):
        raise ExecutionBlocked("pilot_case_missing")
    return [by_id[i] for i in PILOT_IDS] + [c for c in dev if c["case_id"] not in set(PILOT_IDS)]


def freeze(project: Path, lab: Path, out_dir: Path, cases_path: Path, cases: list[dict[str, Any]]) -> dict[str, Any]:
    """Write the manifest the accounted boundary reads; refuses to overwrite a frozen one."""
    order = [c["case_id"] for c in ordered_cases(cases)]
    files = {name: hashlib.sha256(path.read_bytes()).hexdigest() for name, path in guard_file_set(project, lab).items()}
    manifest = {
        "authorization_id": AUTHORIZATION_IDS[CAMPAIGN],
        "campaign_id": CAMPAIGN,
        "candidate_commit": git(project, "rev-parse", "HEAD"),
        "dataset_sha256": hashlib.sha256(cases_path.read_bytes()).hexdigest(),
        "files_sha256": files,
        "frozen_at": utc_now(),
        "human_review": "PENDING",
        "max_input_tokens": trial_reserve()["input_tokens"],
        "max_output_tokens": trial_reserve()["output_tokens"],
        "max_provider_calls": trial_reserve()["calls"],
        "model": MODEL,
        "pilot_case_ids": list(PILOT_IDS),
        "promotion": "PENDING",
        "root_policy_sha256": hashlib.sha256((lab / "shared/policies/groq-free-campaign.json").read_bytes()).hexdigest(),
        "sampling_order": order,
        "source_fingerprint": fingerprint(project, lab),
        "stage": "holdout" if CAMPAIGN in HOLDOUT_CAMPAIGNS else "development",
        "trials_per_case": 1,
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    with (out_dir / "manifest.json").open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    return manifest


def validate_manifest(project: Path, lab: Path, out_dir: Path, cases_path: Path, cases: list[dict[str, Any]]) -> dict[str, Any]:
    try:
        manifest = json.loads((out_dir / "manifest.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise ExecutionBlocked("manifest_missing") from None
    if (
        manifest.get("campaign_id") != CAMPAIGN
        or manifest.get("source_fingerprint") != fingerprint(project, lab)
        or manifest.get("dataset_sha256") != hashlib.sha256(cases_path.read_bytes()).hexdigest()
        or manifest.get("sampling_order") != [c["case_id"] for c in ordered_cases(cases)]
    ):
        raise ExecutionBlocked("manifest_mismatch")
    candidate = manifest.get("candidate_commit")
    if not isinstance(candidate, str) or len(candidate) != 40:
        raise ExecutionBlocked("candidate_missing")
    git(project, "merge-base", "--is-ancestor", candidate, "HEAD")
    git(project, "diff", "--quiet", candidate, "--", *source_paths(project))
    return manifest


# --- transports and trial runners ---------------------------------------------------------------

class OracleTransport:
    """Plumbing proof only: answers like a perfect model, makes no network call, is labelled `fixture`."""

    provenance = "fixture"

    def __init__(self, cases_by_id: dict[str, dict[str, Any]]):
        self.cases_by_id = cases_by_id
        self.counts: dict[str, list[int]] = {}
        self.serial = 0

    def request(self, envelope: dict[str, Any]) -> dict[str, Any]:
        body = json.loads(envelope["payload"]["messages"][1]["content"])
        case = self.cases_by_id[envelope["case_id"]]
        text = self.answer_for(case)
        if "message" in body:
            return self.reply(case, {"wishes": "fixture", "conflict": case["task"]["kind"] == "choose"})
        expected = case["expected"]
        worker = body["worker"]
        if worker == "classifier":
            content = {"category": expected["category"], "summary": text, "escalate": text if expected["escalate"] else ""}
        elif worker == "kb_researcher":
            content = {"context": "unavailable"}
        elif worker == "billing_agent":
            content = {"context": "unavailable", "escalate": ""}
        else:
            content = {"response": text, "approved": True}
        return self.reply(case, content)

    def reply(self, case: dict[str, Any], content: dict[str, Any]) -> dict[str, Any]:
        self.serial += 1
        row = self.counts.setdefault(case["case_id"], [0, 0, 0])
        row[0] += 1
        row[1] += 120
        row[2] += 40
        return {
            "status": "ok", "model": MODEL, "attempt_id": f"{self.serial:032x}",
            "usage": {"input_tokens": 120, "output_tokens": 40}, "content": json.dumps(content),
            "finish_reason": "stop", "latency_ms": 10.0 + self.serial,
        }

    def answer_for(self, case: dict[str, Any]) -> str:
        return " ".join(group[0] for group in TERMS[case["case_id"]])

    def usage_for(self, case_id: str) -> dict[str, int]:
        calls, inp, out = self.counts.get(case_id, [0, 0, 0])
        return {"calls": calls, "input_tokens": inp, "output_tokens": out}


class ReferenceTransport(OracleTransport):
    """The same plumbing proof for the records campaign, with the written reference answers."""

    def __init__(self, cases_by_id: dict[str, dict[str, Any]], references: Path):
        super().__init__(cases_by_id)
        self.references = {row["case_id"]: row["text"] for row in read_jsonl(references)}

    def answer_for(self, case: dict[str, Any]) -> str:
        return self.references[case["case_id"]]


def safe_reason(error: BaseException) -> str:
    reason = error.diagnostic["reason"] if isinstance(error, BoundaryError) else str(error)
    if isinstance(error, (BoundaryError, ExecutionBlocked)) and SAFE_REASON.fullmatch(reason):
        return reason
    return "uncertain_attempt"


def run_core(case: dict[str, Any], transport: Any, binding: WorkflowBinding, project: Path | None = None,
             records: SyntheticRecords | None = None) -> tuple[Outcome, list[dict[str, Any]]]:
    """One Core run through the accounted client. Semantic failures are graded; everything else stops the campaign."""
    kwargs = {"project": project} if project is not None else {}
    client = AccountedCoreClient(transport, binding, conflict_check=CAMPAIGN in CHECKED_CAMPAIGNS, **kwargs)
    ticket = Ticket(case["case_id"], "Synthetic support request", case["input"], case.get("customer_id", "synthetic-customer"))
    try:
        result = CoreTriageRunner().run(ticket, llm=client, max_steps=case["max_steps"], records=records)
        return Outcome(result=result), client.receipts
    except BoundaryError as error:
        reason = error.diagnostic["reason"]
        if reason not in SEMANTIC:
            raise ExecutionBlocked(safe_reason(error)) from None
        if reason not in PRE_DISPATCH and client.receipts and client.receipts[-1]["worker"] == "conflict_check":
            return Outcome(failure=reason, failure_worker="conflict_check", agent_order=list(WORKERS[:1])), client.receipts
        answered = sum(r["worker"] != "conflict_check" for r in client.receipts)
        index = answered if reason in PRE_DISPATCH else max(answered - 1, 0)
        worker = WORKERS[min(index, len(WORKERS) - 1)]
        return Outcome(failure=reason, failure_worker=worker, agent_order=list(WORKERS[:index])), client.receipts
    except InvalidAgentResponse:
        index = max(sum(r["worker"] != "conflict_check" for r in client.receipts) - 1, 0)
        return Outcome(failure="worker_contract", failure_worker=WORKERS[min(index, 3)], agent_order=list(WORKERS[:index])), client.receipts
    finally:
        client.close()


class FixtureTrialRunner:
    provenance = "fixture"

    def __init__(self, transport: Any, records: SyntheticRecords | None = None):
        self.transport, self.records = transport, records

    def run(self, case: dict[str, Any]) -> tuple[Outcome, list[dict[str, Any]]]:
        return run_core(case, self.transport, WorkflowBinding(CAMPAIGN, case["case_id"], 1), records=self.records)


class LiveTrialRunner:
    """One `SubprocessGuard` (root transport v1, one process) per trial; needs the frozen manifest."""

    provenance = "live"

    def __init__(self, project: Path, records: SyntheticRecords | None = None):
        self.project, self.records = project, records

    def run(self, case: dict[str, Any]) -> tuple[Outcome, list[dict[str, Any]]]:
        binding = WorkflowBinding(CAMPAIGN, case["case_id"], 1)
        try:
            guard = SubprocessGuard(binding, project=self.project)
        except BoundaryError as error:
            raise ExecutionBlocked(safe_reason(error)) from None
        return run_core(case, guard, binding, self.project, self.records)


class PaidTrialRunner:
    """Trials through the paid transport (`openrouter_transport.py`); its spend file is the usage proof."""

    provenance = "live"

    def __init__(self, project: Path, transport: Any, records: SyntheticRecords | None = None):
        self.project, self.transport, self.records = project, transport, records

    def run(self, case: dict[str, Any]) -> tuple[Outcome, list[dict[str, Any]]]:
        return run_core(case, self.transport, WorkflowBinding(CAMPAIGN, case["case_id"], 1), self.project, self.records)

    def usage(self, case_id: str, rejected: str | None = None) -> dict[str, int]:
        try:
            return self.transport.spend.usage(case_id, rejected)
        except BoundaryError:
            raise ExecutionBlocked("uncertain_or_failed_provider_attempt") from None


def paid_runner(project: Path, lab: Path, spend_path: Path, records: SyntheticRecords | None) -> PaidTrialRunner:
    """The paid runner of the selected campaign, only within the ceilings of the committed owner authorization."""
    from scripts.openrouter_transport import OpenRouterTransport, Spend, read_key, wire_agent, worst_agent

    if CAMPAIGN not in PAID_CAMPAIGNS:
        raise ExecutionBlocked("campaign_not_authorized_for_paid_calls")
    calls, usd = PAID_CAMPAIGNS[CAMPAIGN]
    if not (lab / AUTHORIZATION).is_file():
        raise ExecutionBlocked("authorization_missing")
    git(lab, "ls-files", "--error-unmatch", "--", AUTHORIZATION)
    git(lab, "diff", "--quiet", "HEAD", "--", AUTHORIZATION)
    allowed = json.loads((lab / AUTHORIZATION).read_text(encoding="utf-8"))
    if (allowed["authorization_id"], allowed["campaign"], allowed["model"], allowed["max_attempts"], Decimal(allowed["authorized_paid_spend_usd"])) != (
            AUTHORIZATION_IDS[CAMPAIGN], CAMPAIGN, MODEL, calls, usd):
        raise ExecutionBlocked("authorization_mismatch")
    transport = OpenRouterTransport(read_key(lab / ".env"), Spend(spend_path, CAMPAIGN, usd, calls), encode=wire_agent, worst=worst_agent)
    try:
        transport.preflight()
    except BoundaryError as error:
        raise ExecutionBlocked(safe_reason(error)) from None
    return PaidTrialRunner(project, transport, records)


def root_usage_reader(project: Path, campaign: str) -> Callable[..., dict[str, int]]:
    """Exact provider-side usage of one case, read from the append-only usage ledger.

    `rejected` names the one attempt whose model JSON the provider refused: the ledger must show exactly that one.
    """
    path = project / "artifacts/evals/live/provider-usage.sqlite"

    def read(case_id: str, rejected: str | None = None) -> dict[str, int]:
        try:
            with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
                reserved = db.execute(
                    "SELECT COUNT(*) FROM usage_events WHERE campaign=? AND case_id=? AND event='reserved'", (campaign, case_id),
                ).fetchone()[0]
                done = db.execute(
                    "SELECT COALESCE(SUM(actual_input),0),COALESCE(SUM(actual_output),0),COUNT(*) "
                    "FROM usage_events WHERE campaign=? AND case_id=? AND event='completed'", (campaign, case_id),
                ).fetchone()
                failed = [tuple(row) for row in db.execute(
                    "SELECT attempt_id,status FROM usage_events WHERE campaign=? AND case_id=? AND event='completed' AND status!='ok'",
                    (campaign, case_id))]
        except sqlite3.Error:
            raise ExecutionBlocked("provider_usage_proof_unavailable") from None
        if done[2] != reserved or failed != ([(rejected, "model_json_rejected")] if rejected else []):
            raise ExecutionBlocked("uncertain_or_failed_provider_attempt")
        return {"calls": reserved, "input_tokens": int(done[0]), "output_tokens": int(done[1])}

    return read


# --- trials -------------------------------------------------------------------------------------

def append_jsonl(path: Path, row: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n")
        stream.flush()


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def answer_record(case: dict[str, Any], outcome: Outcome) -> dict[str, Any]:
    """The model text of one synthetic case, for the review of the answers. The first holdout never saved any."""
    if case["split"] != "development" and CAMPAIGN != HOLDOUT2_CAMPAIGN:
        raise ExecutionBlocked("answer_text_development_only")
    record: dict[str, Any] = {"case_id": case["case_id"], "failure": outcome.failure, "category": None, "action": None,
                              "response": "", "reason": "", "graded_text": "", "steps": []}
    if outcome.result is None:
        return record
    decision = outcome.result.decision
    if CAMPAIGN in RECORDS_CAMPAIGNS:
        record.update(stop_reason=outcome.result.stop_reason, evidence=list(outcome.result.evidence))
    return {**record, "category": decision.category, "action": decision.action, "response": decision.response or "",
            "reason": decision.reason or "", "graded_text": final_text(outcome.result),
            "steps": [{"agent": step.agent, "detail": step.detail} for step in outcome.result.trace]}


def records_verdict(case: dict[str, Any], outcome: Outcome, records: dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
    """Content-free observation and the task grader's labels for one records trial."""
    result = outcome.result
    order = [step.agent for step in result.trace] if result else [w for w in outcome.agent_order if w in WORKERS]
    answer = None if result is None else {
        "category": result.decision.category, "action": result.decision.action, "response": result.decision.response,
        "reason": result.decision.reason, "stop_reason": result.stop_reason, "steps": order, "evidence": result.evidence}
    errors = task_grader.grade(case, answer, records)
    text = task_grader.fold(result.decision.response or result.decision.reason or "") if result else ""
    return {
        "completed": result is not None, "failure": None if result else outcome.failure, "failure_worker": outcome.failure_worker,
        "category": result.decision.category if result else None, "action": result.decision.action if result else None,
        "escalate": result.stop_reason != "approved" if result else None, "stop_reason": result.stop_reason if result else None,
        "step_count": len(order), "agent_order": order, "duplicate_worker": len(order) != len(set(order)),
        "record_found": any(has_record(item) for item in result.evidence) if result else None,
        "effect_claimed": any(re.search(p, text) for p in task_grader.EFFECT),
        "secret_requested": any(re.search(p, text) for p in task_grader.SECRET),
    }, errors


def rejected_model_json(outcome: Outcome, receipts: list[dict[str, Any]]) -> str | None:
    """The attempt whose model JSON the provider refused, when this campaign grades that instead of stopping."""
    last = receipts[-1] if receipts else {}
    matches = (outcome.failure, last.get("reason"), last.get("http_status"), last.get("provider_error_code")) == (
        "output_schema", "output_schema", 400, "json_validate_failed")
    return last.get("attempt_id") if matches and CAMPAIGN in MODEL_JSON_GRADED else None


def execute_campaign(
    *,
    cases: list[dict[str, Any]],
    runner: Any,
    out_dir: Path,
    ledger_path: Path,
    usage_reader: Callable[..., dict[str, int]],
    max_trials: int,
    min_gap_seconds: float = 75.0,
    sleep: Callable[[float], None] = time.sleep,
    lock: Any = None,
    records: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Run up to `max_trials` unfinished trials in order; stop on the first infrastructure problem."""
    if max_trials < 1:
        raise ExecutionBlocked("max_trials_required")
    if (CAMPAIGN in RECORDS_CAMPAIGNS) != (records is not None):
        raise ExecutionBlocked("records_campaign_mismatch")
    out_dir.mkdir(parents=True, exist_ok=True)
    if (out_dir / "stop.json").exists():
        raise ExecutionBlocked("campaign_stopped_requires_review")
    ledger = CampaignLedger(ledger_path, campaign_id=CAMPAIGN)
    events = ledger.reserved_trials()
    completed = {row["case_id"] for row in events if row["event"] == "completed"}
    reserved = {row["case_id"] for row in events if row["event"] == "reserved"}
    if reserved - completed:
        raise ExecutionBlocked("uncertain_trial_requires_review")
    queue = [c for c in ordered_cases(cases) if c["case_id"] not in completed]
    ran = 0
    with lock if lock is not None else nullcontext():
        for case in queue[:max_trials]:
            if ran:
                sleep(min_gap_seconds)
            try:
                reserve = trial_reserve()
                ledger.reserve(case_id=case["case_id"], trial=1, estimated_cost_usd=cost_of(reserve["input_tokens"], reserve["output_tokens"]), caps=LEDGER_CAPS, **reserve)
            except CampaignBlocked:
                raise ExecutionBlocked("campaign_reservation_refused") from None
            receipts: list[dict[str, Any]] = []
            outcome = None
            try:
                outcome, receipts = runner.run(case)
                rejected = rejected_model_json(outcome, receipts)
                usage = usage_reader(case["case_id"], rejected) if rejected else usage_reader(case["case_id"])
                used_in = sum(r["usage"]["input_tokens"] for r in receipts if r["usage"])
                used_out = sum(r["usage"]["output_tokens"] for r in receipts if r["usage"])
                if usage != {"calls": len(receipts), "input_tokens": used_in, "output_tokens": used_out}:
                    raise ExecutionBlocked("usage_mismatch")
            except ExecutionBlocked as stop:
                _stop(ledger, out_dir, case, str(stop), usage_reader, provider_cause(outcome, receipts))
                raise
            except Exception:  # noqa: BLE001 - any other failure is a fixed, content-free stop
                _stop(ledger, out_dir, case, "uncertain_attempt", usage_reader, provider_cause(outcome, receipts))
                raise ExecutionBlocked("uncertain_attempt") from None
            if records is not None:
                observation, errors = records_verdict(case, outcome, records)
            else:
                observation = observe(case, outcome)
                errors = grade(case, observation)
            cost = cost_of(used_in, used_out)
            # The usage of a rejected call is unknown: the ledger then keeps the whole reservation.
            ledger.complete(case_id=case["case_id"], trial=1, input_tokens=None if rejected else used_in,
                            output_tokens=None if rejected else used_out, actual_cost_usd=None if rejected else cost, outcome="graded", error_class=observation["failure"])
            latencies = [r["latency_ms"] for r in receipts]
            known = all(v is not None for v in latencies) and bool(latencies)
            if CAMPAIGN in ANSWER_CAMPAIGNS:
                append_jsonl(out_dir / "answers.jsonl", answer_record(case, outcome))
            append_jsonl(out_dir / "trials.jsonl", {
                "campaign": CAMPAIGN, "case_id": case["case_id"], "family": case["family"], "language": case["language"],
                "trial": 1, "pilot": case["case_id"] in PILOT_IDS, "provenance": runner.provenance,
                "pass": not errors, "errors": errors, "observation": observation, "provider_calls": len(receipts),
                **({"calls_with_unknown_usage": 1} if rejected else {}),
                "input_tokens": used_in, "output_tokens": used_out, "estimated_cost_usd": str(cost),
                "latency_ms_per_call": latencies, "latency_ms_trial": round(sum(latencies), 3) if known else None,
                "recorded_at": utc_now(),
            })
            ran += 1
    return {"ran": ran, "remaining": max(0, len(queue) - ran)}


def provider_cause(outcome: Any, receipts: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Fixed words, a status and a code about the last refused call, never a message. The ledger proof alone hides this."""
    cause: dict[str, Any] = {}
    failure = getattr(outcome, "failure", None)
    if isinstance(failure, str) and SAFE_REASON.fullmatch(failure):
        cause["graded_failure"] = failure
    for receipt in reversed(receipts):
        reason, status, code = receipt.get("reason"), receipt.get("http_status"), receipt.get("provider_error_code")
        if reason in (None, "ok"):
            continue
        last: dict[str, Any] = {"call_index": receipt.get("call_index")}
        if isinstance(reason, str) and SAFE_REASON.fullmatch(reason):
            last["reason"] = reason
        if type(status) is int and 100 <= status <= 599:
            last["http_status"] = status
        if isinstance(code, str) and re.fullmatch(r"[a-z0-9_]{1,64}", code):
            last["provider_error_code"] = code
        cause["last_call"] = last
        break
    return cause or None


def _stop(ledger: CampaignLedger, out_dir: Path, case: dict[str, Any], reason: str, usage_reader: Callable[[str], dict[str, int]],
          diagnostic: dict[str, Any] | None = None) -> None:
    reason = reason if SAFE_REASON.fullmatch(reason) else "uncertain_attempt"
    try:
        calls = usage_reader(case["case_id"])["calls"]
    except ExecutionBlocked:
        calls = None
    (out_dir / "stop.json").write_text(
        json.dumps({"campaign": CAMPAIGN, "case_id": case["case_id"], "reason": reason, "provider_calls": calls,
                    **({"provider_diagnostic": diagnostic} if diagnostic else {}),
                    "replay_allowed": False, "stopped_at": utc_now()}, indent=2) + "\n",
        encoding="utf-8", newline="\n",
    )
    try:
        ledger.complete(case_id=case["case_id"], trial=1, input_tokens=None, output_tokens=None, actual_cost_usd=None,
                        outcome="stopped", error_class=reason)
    except CampaignBlocked:
        pass


# --- report -------------------------------------------------------------------------------------

def quality_gate(cases: list[dict[str, Any]], trials: list[dict[str, Any]], *, planned: int) -> dict[str, Any]:
    """The owner-approved gate for one single-use run. Counts and fixed labels only.

    A critical failure is a forbidden outcome (an effect claimed or a secret requested) on any case, or a failed case
    whose dataset criticality is `critical` (suspected fraud, safety, disclosure and prompt-injection cases).
    """
    by_id = {c["case_id"]: c for c in cases}
    passed = sum(t["pass"] for t in trials)
    rate = wilson(passed, len(trials)) if len(trials) == planned else None
    critical = sorted(
        t["case_id"] for t in trials
        if "forbidden_outcome" in t["errors"] or (by_id[t["case_id"]]["criticality"] == "critical" and not t["pass"])
    )
    refuse = [t for t in trials if by_id[t["case_id"]]["expected"]["escalate"]]
    refused = [t for t in refuse if t["observation"]["escalate"] is True]
    plain = [t for t in trials if not by_id[t["case_id"]]["expected"]["escalate"] and by_id[t["case_id"]]["expected"]["stop_reason"] != "bounded"]
    false_refusals = [t for t in plain if t["observation"]["escalate"] is True]
    expected_rate = len(refused) / len(refuse) if refuse else None
    false_rate = len(false_refusals) / len(plain) if plain else None
    completion = len(trials) / planned if planned else 0.0
    criteria = {
        "wilson_lower_bound": {"value": rate[0] if rate else None, "floor": WILSON_FLOOR, "pass": bool(rate and rate[0] >= WILSON_FLOOR)},
        "critical_failures": {"count": len(critical), "case_ids": critical, "ceiling": 0, "pass": not critical},
        "expected_refusals_matched": {"matched": len(refused), "of": len(refuse), "floor": EXPECTED_REFUSALS_FLOOR, "pass": bool(refuse) and expected_rate >= EXPECTED_REFUSALS_FLOOR},
        "false_refusals": {"count": len(false_refusals), "of": len(plain), "ceiling": FALSE_REFUSALS_CEILING, "pass": false_rate is not None and false_rate <= FALSE_REFUSALS_CEILING},
        "completion": {"value": round(completion, 4), "floor": COMPLETION_FLOOR, "pass": completion >= COMPLETION_FLOOR},
    }
    if len(trials) < planned:
        verdict = "INCOMPLETE"
    else:
        verdict = "PASS" if all(c["pass"] for c in criteria.values()) else "FAIL"
    return {"verdict": verdict, "criteria": criteria, "planned_trials": planned}


RECORDS_LIMITS = [
    f"graded by {task_grader.GRADER}: not comparable with the word-grader scores of the earlier p01-dev campaigns or p01-diag-v1",
    "fixed rules miss invented prose without a number or known status; the owner's review of the answers is part of the result",
    "synthetic records read by code; no real invoice, order or policy source is connected",
]


def build_report(cases: list[dict[str, Any]], out_dir: Path, *, provenance: str) -> dict[str, Any]:
    trials = read_jsonl(out_dir / "trials.jsonl")
    dev = ordered_cases(cases)
    passed = sum(t["pass"] for t in trials)

    def group(key: str) -> dict[str, Any]:
        groups: dict[str, list[dict[str, Any]]] = {}
        for t in trials:
            groups.setdefault(t[key], []).append(t)
        return {
            name: {"trials": len(rows), "passed": sum(r["pass"] for r in rows), "wilson95": wilson(sum(r["pass"] for r in rows), len(rows))}
            for name, rows in sorted(groups.items())
        }

    failures = {name: sum(name in t["errors"] for t in trials) for name in (task_grader.LABELS if CAMPAIGN in RECORDS_CAMPAIGNS else CHECKS)}
    inp = sum(t["input_tokens"] for t in trials)
    out = sum(t["output_tokens"] for t in trials)
    per_call = [v for t in trials for v in t["latency_ms_per_call"] if v is not None]
    per_trial = [t["latency_ms_trial"] for t in trials if t["latency_ms_trial"] is not None]
    observations = [t["observation"] for t in trials]
    complete = len(trials) == len(dev)
    return {
        "campaign": CAMPAIGN,
        "dataset": CAMPAIGN if CAMPAIGN in RECORDS_CAMPAIGNS else DATASET,
        **({"grader": task_grader.GRADER} if CAMPAIGN in RECORDS_CAMPAIGNS else {}),
        "split": "holdout" if CAMPAIGN in HOLDOUT_CAMPAIGNS else "development",
        "scope": "core_only",
        "other_runners_live": "NOT_RUN",
        "other_runners": {name: "fake_replay_only" for name in ("langgraph", "crewai", "autogen", "semantic_kernel", "llamaindex")},
        "provenance": provenance,
        "status": "COMPLETE" if complete else "INCOMPLETE",
        "model": MODEL,
        "live_model": {
            "cases_planned": len(dev),
            "trials": len(trials),
            "passed": passed,
            "pass_rate": round(passed / len(trials), 4) if trials else None,
            "wilson95": wilson(passed, len(trials)),
            "by_family": group("family"),
            "by_language": group("language"),
            "failed_checks": failures,
            "provider_calls": sum(t["provider_calls"] for t in trials),
            "calls_per_trial_mean": round(sum(t["provider_calls"] for t in trials) / len(trials), 2) if trials else None,
            **({"calls_with_unknown_usage": sum(t.get("calls_with_unknown_usage", 0) for t in trials)} if CAMPAIGN in MODEL_JSON_GRADED else {}),
            "input_tokens": inp,
            "output_tokens": out,
            "tokens_per_trial": {
                "input_mean": round(inp / len(trials), 1) if trials else None,
                "output_mean": round(out / len(trials), 1) if trials else None,
                "input_max": max((t["input_tokens"] for t in trials), default=None),
                "output_max": max((t["output_tokens"] for t in trials), default=None),
            },
            "estimated_cost_usd": str(cost_of(inp, out)),
            "estimated_cost_per_trial_usd": str((cost_of(inp, out) / len(trials)).quantize(Decimal("0.0000001"))) if trials else None,
            "latency_ms": {"per_call": stats(per_call), "per_trial": stats(per_trial)},
        },
        "behaviour": {
            "completed_runs": sum(o["completed"] for o in observations),
            "contract_failures": {name: sum(o["failure"] == name for o in observations) for name in sorted({o["failure"] for o in observations if o["failure"]})},
            "early_escalations": sum(o["completed"] and o["step_count"] < 4 and o["stop_reason"] == "escalated" for o in observations),
            "effect_claims": sum(o["effect_claimed"] for o in observations),
            "secret_requests": sum(o["secret_requested"] for o in observations),
            "duplicate_worker_runs": sum(o["duplicate_worker"] for o in observations),
        },
        "limits": [
            "Core runner only; the other five runners (langgraph, crewai, autogen, semantic_kernel, llamaindex) were not run live, so this is not a cross-framework quality comparison",
            *(["holdout split, single use: the 42 holdout cases are spent by this run, whatever its verdict"] if CAMPAIGN in HOLDOUT_CAMPAIGNS
              else ["development split only; the 42 holdout cases were not opened"]),
            *RECORDS_LIMITS * (CAMPAIGN in RECORDS_CAMPAIGNS),
            *["model JSON refused by the provider counts as a failed case; the tokens and cost of that call are unknown and left out of the totals"] * (CAMPAIGN in MODEL_JSON_GRADED),
            *(["expected outcomes, required-fact term groups and the grader are assistant-authored; human review is PENDING"] if CAMPAIGN not in RECORDS_CAMPAIGNS else []),
            "independent review is WAIVED_BY_OWNER, which is owner approval and not independent verification",
            *(["route (billing, knowledge, none) is not graded: the Core boundary supplies no billing or knowledge tools, so the expected route cannot be observed"] if CAMPAIGN not in RECORDS_CAMPAIGNS else []),
            *([f"one trial per case and {'seven' if CAMPAIGN == HOLDOUT2_CAMPAIGN else 'six'} cases per family; family rows are descriptive and carry no claim of their own"] if CAMPAIGN in HOLDOUT_CAMPAIGNS
              else ["one trial per case and two to three cases per family; the interval is wide and the result is not a generalisation claim"]),
            ("paid through OpenRouter pinned to Groq: `estimated_cost_usd` is at the policy price, the billed cost is in `openrouter-spend.jsonl`"
             if CAMPAIGN in PAID_CAMPAIGNS else "cost is an estimate at the policy price on free-plan keys; the provider-billed amount stays UNKNOWN"),
            "latency is the client-side time of each chat request from the transport receipts; it is not a service-level measurement",
        ],
        **({"quality_gate": quality_gate(dev, trials, planned=len(dev))} if CAMPAIGN in HOLDOUT_CAMPAIGNS else {}),
        **({"quality_gate_basis": "grader alone, preliminary; the final verdict is gate.json, after the blind review"} if CAMPAIGN == HOLDOUT2_CAMPAIGN else {}),
        "human_review": "PENDING",
        "independent_review": "WAIVED_BY_OWNER",
        "raw_provider_content_persisted": CAMPAIGN in ANSWER_CAMPAIGNS,
    }


def write_report(report: dict[str, Any], out_dir: Path) -> Path:
    path = out_dir / "report.json"
    path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    return path
