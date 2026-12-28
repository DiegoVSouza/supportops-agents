"""Accounted single-attempt boundary for the real Core worker loop.

The owning execution manifest stays disabled until durable campaign dispatch,
allocation and candidate provenance are completed in their owning phase.
"""

from __future__ import annotations

import json
import hashlib
import math
import os
import queue
import re
import subprocess
import sys
import sqlite3
import threading
from contextlib import closing, contextmanager, suppress
from decimal import Decimal
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

PROJECT = Path(__file__).resolve().parents[2]
MODEL = "openai/gpt-oss-20b"
WORKERS = ("classifier", "kb_researcher", "billing_agent", "responder")
CONTRACTS = {
    "classifier": {
        "category": "billing|account_access|technical|shipping|other",
        "summary": "nonempty text",
        "escalate": "reason or empty string",
    },
    "kb_researcher": {"context": "supported knowledge evidence or unavailable"},
    "billing_agent": {
        "context": "supported billing evidence or unavailable",
        "escalate": "reason or empty string",
    },
    "responder": {"response": "nonempty text", "approved": "boolean"},
}
REASONS = {
    "account_lease_busy",
    "account_policy_or_registry_changed",
    "registered_project_ledger_missing_or_replaced",
    "usage_exists_without_registry_reference",
    "cumulative_account_or_project_cap",
    "provider_model_mismatch_requires_review",
    "accounting_overrun_requires_reconciliation",
    "provider_cooldown_checkpoint",
    "provider_request_capacity_checkpoint",
    "provider_token_capacity_checkpoint",
    "uncertain_attempt_requires_reconciliation",
    "attempt_already_reserved_or_completed",
    "per_call_token_cap",
    "root_credentials_unavailable",
    "numbered_credentials_missing",
    "owning_project_execution_not_authorized",
    "owning_project_execution_manifest_missing",
    "full_request_input_bound_exceeds_cap",
    "original_output_cap_exceeded",
    "model_or_output_schema",
    "provider_protocol_failure",
    "transport",
    "quota",
    "rate_limit",
    "request_schema",
    "output_schema",
    "output_truncated",
    "tool_selection",
    "credential",
    "model_access",
    "accounting",
    "accounting_overrun",
    "free_token_minute_checkpoint",
    "free_request_minute_checkpoint",
    "free_request_day_checkpoint",
    "free_token_day_checkpoint",
    "project_request_cap_exceeded",
    "account_request_cap_exceeded",
    "guard_denied",
    "protocol_failure",
    "provider_timeout_uncertain",
    "transport_start_timeout",
    "call_limit",
    "worker_order",
    "worker_contract",
    "workflow_stopped",
    "configuration",
    "OTHER",
}
START_WAIT_SECONDS = 80
ERROR_CODES = {
    "json_validate_failed",
    "tool_use_failed",
    "context_length_exceeded",
    "invalid_request_error",
    "invalid_api_key",
    "authentication_error",
    "model_not_found",
    "model_permission_blocked",
    "rate_limit_exceeded",
    "insufficient_quota",
    "billing_hard_limit_reached",
    "blocked_api_access",
    "OTHER",
}


class BoundaryError(RuntimeError):
    """Only typed, allowlisted diagnostics cross this boundary."""

    def __init__(self, reason: str, result: Mapping[str, Any] | None = None):
        self.diagnostic = diagnostic({**(result or {}), "reason": reason})
        super().__init__(self.diagnostic["reason"])


def diagnostic(result: Mapping[str, Any]) -> dict[str, Any]:
    reason = result.get("reason")
    status = result.get("http_status")
    code = result.get("provider_error_code")
    attempt = result.get("attempt_id")
    return {
        "reason": reason if isinstance(reason, str) and reason in REASONS else "OTHER",
        "http_status": status if type(status) is int and 100 <= status <= 599 else None,
        "provider_error_code": code
        if isinstance(code, str) and code in ERROR_CODES
        else "OTHER"
        if code is not None
        else None,
        "attempt_id": attempt
        if isinstance(attempt, str) and re.fullmatch(r"[0-9a-f]{32}", attempt)
        else None,
    }


@dataclass(frozen=True)
class WorkflowBinding:
    campaign_id: str
    case_id: str
    trial: int

    def __post_init__(self):
        if any(
            not isinstance(value, str)
            or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}", value)
            for value in (self.campaign_id, self.case_id)
        ):
            raise BoundaryError("guard_denied")
        if type(self.trial) is not int or not 1 <= self.trial <= 3:
            raise BoundaryError("guard_denied")


def worker_response_format(agent: str) -> dict[str, Any]:
    """Use the model's native strict schema; semantic validators still apply."""
    if agent not in CONTRACTS:
        raise BoundaryError("worker_contract")
    properties = {name: {"type": "boolean" if name == "approved" else "string"}
                  for name in CONTRACTS[agent]}
    if agent == "classifier":
        properties["category"]["enum"] = ["billing", "account_access", "technical", "shipping", "other"]
    return {"type": "json_schema", "json_schema": {
        "name": "supportops_" + agent, "strict": True,
        "schema": {"type": "object", "properties": properties,
                   "required": list(properties), "additionalProperties": False}}}


def structural_diagnostic(agent: str, output: Any) -> dict[str, Any]:
    """Expose only contract-owned names and bounded counts; never model values."""
    fields = set(CONTRACTS[agent])
    if type(output) is not dict:
        return {"object": False}
    return {"object": True,
            "missing_fields": sorted(fields - output.keys()),
            "unexpected_field_count": len(output.keys() - fields),
            "wrong_type_fields": sorted(name for name in fields & output.keys()
                                        if type(output[name]) is not (bool if name == "approved" else str)),
            "blank_required_fields": sorted(name for name in fields & output.keys()
                                            if name != "escalate" and type(output[name]) is str and not output[name].strip()),
            "category_allowed": (output.get("category") in {"billing", "account_access", "technical", "shipping", "other"})
                                if agent == "classifier" and type(output.get("category")) is str else None}


def worker_prompt(text: str, agent: str) -> str:
    """Shared head plus the worker's own `[name]` section; a prompt without sections is used whole."""
    head, *parts = re.split(r"^\[([a-z_]+)\]$", text, flags=re.MULTILINE)
    if not parts:
        return head.strip()
    sections = dict(zip(parts[::2], parts[1::2]))
    if agent not in sections:
        raise BoundaryError("configuration")
    return head.strip() + "\n" + sections[agent].strip()


def build_payload(
    agent: str, state: Mapping[str, Any], *, project: Path = PROJECT
) -> dict[str, Any]:
    if agent not in CONTRACTS:
        raise BoundaryError("worker_contract")
    fields = {"ticket", "category", "classification", "kb_context", "billing_context", "response", "next_step"}
    if not isinstance(state, Mapping) or set(state) - fields:
        raise BoundaryError("worker_contract")
    ticket = state.get("ticket", {})
    if not isinstance(ticket, Mapping) or set(ticket) - {
        "id",
        "subject",
        "description",
        "customer_id",
    }:
        raise BoundaryError("worker_contract")
    if any(not isinstance(value, str) for value in ticket.values()) or any(
        not isinstance(value, str) for name, value in state.items() if name != "ticket"
    ):
        raise BoundaryError("worker_contract")
    try:
        prompt = worker_prompt((project / "agent/prompts/live-core.md").read_text(encoding="utf-8"), agent)
    except (OSError, UnicodeError):
        raise BoundaryError("configuration") from None
    content = json.dumps(
        {"worker": agent, "contract": CONTRACTS[agent], "input": dict(state)},
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False,
    )
    payload = {
        "model": MODEL,
        "messages": [{"role": "system", "content": prompt}, {"role": "user", "content": content}],
        "max_completion_tokens": 256,
        "temperature": 0,
        "reasoning_effort": "low",
        "include_reasoning": False,
        "response_format": worker_response_format(agent),
    }
    input_bound(payload)
    return payload


# The separate contradiction question (phases 092 and 093). It is larger than a worker request, so only the paid route can send it.
CHECK_BYTES, CHECK_OUTPUT, CHECK_INDEX = 3072, 1024, 5
CHECK_FORMAT = {"type": "json_schema", "json_schema": {"name": "conflict_check", "strict": True, "schema": {
    "type": "object", "properties": {"wishes": {"type": "string"}, "conflict": {"type": "boolean"}},
    "required": ["wishes", "conflict"], "additionalProperties": False}}}


def conflict_payload(text: str, *, project: Path = PROJECT) -> dict[str, Any]:
    try:
        question = (project / "agent/prompts/conflict-check.md").read_text(encoding="utf-8").strip()
    except (OSError, UnicodeError):
        raise BoundaryError("configuration") from None
    payload = {"messages": [{"role": "system", "content": question}, {"role": "user", "content": json.dumps({"message": text}, ensure_ascii=False)}],
               "max_completion_tokens": CHECK_OUTPUT, "temperature": 0, "reasoning_effort": "medium", "include_reasoning": False, "response_format": CHECK_FORMAT}
    conflict_bound(payload)
    return payload


def conflict_bound(payload: dict[str, Any]) -> int:
    """A token is at least one byte; 384 covers the chat framing."""
    bound = len(json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")) + 384
    if payload.get("response_format") != CHECK_FORMAT or payload.get("max_completion_tokens") != CHECK_OUTPUT or bound > CHECK_BYTES:
        raise BoundaryError("request_schema")
    return bound


def input_bound(payload: dict[str, Any]) -> int:
    if (
        not isinstance(payload, dict)
        or set(payload)
        != {
            "model",
            "messages",
            "max_completion_tokens",
            "temperature",
            "reasoning_effort",
            "include_reasoning",
            "response_format",
        }
        or payload.get("response_format") not in [worker_response_format(worker) for worker in WORKERS]
        or payload.get("model") != MODEL
        or payload.get("include_reasoning") is not False
        or type(payload.get("temperature")) not in (int, float)
        or payload.get("temperature") != 0
        or payload.get("reasoning_effort") != "low"
    ):
        raise BoundaryError("request_schema")
    messages = payload["messages"]
    if (
        not isinstance(messages, list)
        or len(messages) != 2
        or any(
            not isinstance(message, dict)
            or set(message) != {"role", "content"}
            or message.get("role") != role
            or not isinstance(message.get("content"), str)
            for message, role in zip(messages, ("system", "user"))
        )
    ):
        raise BoundaryError("request_schema")
    normalized = {
        **payload,
        "model": MODEL,
        "stream": False,
        "include_reasoning": False,
        "reasoning_effort": payload.get("reasoning_effort", "low"),
    }
    try:
        encoded = json.dumps(
            normalized, ensure_ascii=False, separators=(",", ":"), allow_nan=False
        ).encode("utf-8")
    except (ValueError, TypeError, UnicodeError):
        raise BoundaryError("request_schema") from None
    bound = (
        len(encoded)
        + 256
        + 64 * len(normalized["messages"])
        + 128 * len(normalized.get("tools", []))
    )
    if (
        bound > 2048
        or type(payload.get("max_completion_tokens")) is not int
        or not 1 <= payload["max_completion_tokens"] <= 256
    ):
        raise BoundaryError("request_schema")
    return bound


def validate_output(agent: str, output: Any, *, fixture_plan: bool = False) -> dict[str, Any]:
    fields = set(CONTRACTS[agent])
    if fixture_plan and agent == "classifier" and isinstance(output, dict) and "read_plan" in output:
        fields.add("read_plan")
    if not isinstance(output, dict) or set(output) != fields:
        raise BoundaryError("worker_contract")
    for field, value in output.items():
        if field == "read_plan":
            if not isinstance(value, dict) or set(value) != {"tools"}:
                raise BoundaryError("worker_contract")
        elif field == "approved":
            if type(value) is not bool:
                raise BoundaryError("worker_contract")
        elif not isinstance(value, str) or (field != "escalate" and not value.strip()):
            raise BoundaryError("worker_contract")
    if agent == "classifier" and output["category"] not in {
        "billing",
        "account_access",
        "technical",
        "shipping",
        "other",
    }:
        raise BoundaryError("worker_contract")
    return output


class AccountedCoreClient:
    """Actual Core LLMClient with stable call indexes and no replay or retries."""

    def __init__(self, transport, binding: WorkflowBinding, *, project: Path = PROJECT, conflict_check: bool = False):
        if getattr(transport, "provenance", None) not in {"live", "fixture"}:
            raise BoundaryError("guard_denied")
        self.transport, self.binding, self.project = transport, binding, project
        self.conflict_check, self.checked = conflict_check, False
        self.started = 0
        self.stopped = False
        self.receipts: list[dict[str, Any]] = []
        self.last_failure: dict[str, Any] | None = None

    def close(self):
        self.stopped = True
        close = getattr(self.transport, "close", None)
        if callable(close):
            with suppress(Exception):
                close()

    @contextmanager
    def _closing_on_error(self):
        """Any failure ends the workflow; only typed, allowlisted reasons leave it."""
        try:
            yield
        except BoundaryError as error:
            self.close()
            self.last_failure = error.diagnostic
            raise
        except (KeyboardInterrupt, SystemExit):
            self.close()
            self.last_failure = diagnostic({"reason": "provider_timeout_uncertain"})
            raise
        except Exception:
            self.close()
            error = BoundaryError("provider_timeout_uncertain")
            self.last_failure = error.diagnostic
            raise error from None

    def complete(self, agent: str, state: Mapping[str, Any]) -> Mapping[str, Any]:
        with self._closing_on_error():
            if self.stopped:
                raise BoundaryError("workflow_stopped")
            if self.started >= 4:
                raise BoundaryError("call_limit")
            if agent != WORKERS[self.started]:
                raise BoundaryError("worker_order")
            payload = build_payload(agent, state, project=self.project)
            self.started += 1  # Never roll back a possibly dispatched call index.
            output = self._exchange(agent, payload, self.started, input_bound(payload), 256)
            if output.get("escalate") or agent == "responder":
                self.close()
            return output

    def check_conflict(self, text: str) -> bool:
        """The separate contradiction question, once, right after the classifier. It is not a worker."""
        with self._closing_on_error():
            if self.stopped:
                raise BoundaryError("workflow_stopped")
            if not self.conflict_check or self.checked or self.started != 1:
                raise BoundaryError("worker_order")
            payload = conflict_payload(text, project=self.project)
            self.checked = True
            return self._exchange("conflict_check", payload, CHECK_INDEX, conflict_bound(payload), CHECK_OUTPUT)["conflict"]

    def _exchange(self, agent: str, payload: dict[str, Any], index: int, most_input: int, most_output: int) -> Mapping[str, Any]:
        """One request and every check of its answer. The caller closes the client on any error."""
        result = self.transport.request(
            {
                "operation": "complete",
                "campaign_id": self.binding.campaign_id,
                "case_id": self.binding.case_id,
                "trial": self.binding.trial,
                "call_index": index,
                "payload": payload,
                "timeout_seconds": 20,
            }
        )
        if not isinstance(result, dict):
            raise BoundaryError("protocol_failure")
        safe = diagnostic(result)
        if safe["attempt_id"]:
            observed = result.get("usage")
            usage_copy = (
                {name: observed[name] for name in ("input_tokens", "output_tokens")}
                if isinstance(observed, dict)
                and all(
                    type(observed.get(name)) is int and observed[name] >= 0
                    for name in ("input_tokens", "output_tokens")
                )
                else None
            )
            latency = result.get("latency_ms")
            self.receipts.append(
                {
                    **safe,
                    "call_index": index,
                    "worker": agent,
                    "provenance": self.transport.provenance,
                    "usage": usage_copy,
                    "latency_ms": latency
                    if type(latency) in (int, float)
                    and math.isfinite(latency)
                    and 0 <= latency <= 60000
                    else None,
                }
            )
        if result.get("status") != "ok":
            raise BoundaryError(safe["reason"], result)
        usage = result.get("usage")
        if not isinstance(usage, dict) or any(
            type(usage.get(name)) is not int or usage[name] < 0
            for name in ("input_tokens", "output_tokens")
        ):
            raise BoundaryError("accounting", result)
        if (
            not safe["attempt_id"]
            or result.get("model") != MODEL
            or usage["input_tokens"] > most_input
            or usage["output_tokens"] > most_output
        ):
            raise BoundaryError("accounting", result)
        if result.get("tool_calls"):
            raise BoundaryError("tool_selection", result)
        if result.get("finish_reason") != "stop":
            raise BoundaryError("output_truncated", result)
        content = result.get("content")
        if not isinstance(content, str) or len(content.encode("utf-8")) > 8192:
            raise BoundaryError("output_schema", result)
        try:
            decoded = json.loads(content)
            if agent == "conflict_check":
                if type(decoded) is not dict or set(decoded) != {"wishes", "conflict"} or type(decoded["conflict"]) is not bool:
                    raise BoundaryError("worker_contract", result)
                return decoded
            try:
                output = validate_output(agent, decoded, fixture_plan=self.transport.provenance == "fixture")
            except BoundaryError:
                failure = BoundaryError("worker_contract", result)
                failure.diagnostic["structure"] = structural_diagnostic(agent, decoded)
                raise failure from None
        except (ValueError, TypeError):
            raise BoundaryError("output_schema", result) from None
        return output


class SubprocessGuard:
    """Documented root transport v1, fixed to P01; never handles provider keys."""

    provenance = "live"

    def __init__(self, binding: WorkflowBinding, *, project: Path = PROJECT):
        self.project, self.binding = project, binding
        self.process = None
        self.stopped = False
        self.next_index = 1
        try:
            owner = json.loads((project / "evals/live-execution.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            raise BoundaryError("guard_denied") from None
        if (
            not isinstance(owner, dict)
            or owner.get("project") != "p01"
            or owner.get("execution_enabled") is not True
            or owner.get("synthetic_only") is not True
            or owner.get("protocol_version") != 1
            or owner.get("account_policy") != "groq-free-live-readiness-v1"
            or owner.get("provider_timeout_seconds") != 20
            or type(owner.get("provider_timeout_seconds")) not in (int, float)
            or owner.get("authorized_paid_spend_usd") != "0.00"
            or not isinstance(owner.get("approved_campaigns"), list)
            or binding.campaign_id not in owner.get("approved_campaigns", [])
        ):
            raise BoundaryError("guard_denied")
        self._verify_dispatch_binding(owner)

    def _verify_dispatch_binding(self, owner):
        """Read-only prerequisites; missing/future campaign work cannot authorize a call."""
        root = self.project.parents[1]
        try:
            allocation = owner["allocations"][self.binding.campaign_id]
            if (
                allocation["stage"] not in {"pilot", "development", "holdout", "operation"}
                or self.binding.case_id not in allocation["case_ids"]
                or self.binding.trial > allocation["trials_per_case"]
            ):
                raise ValueError
            manifest_path = (
                self.project / "artifacts/evals/live" / self.binding.campaign_id / "manifest.json"
            )
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            candidate = manifest["candidate_commit"]
            if (
                not isinstance(candidate, str)
                or not re.fullmatch(r"[0-9a-f]{40}", candidate)
                or manifest["campaign_id"] != self.binding.campaign_id
                or manifest["stage"] != allocation["stage"]
                or manifest["sampling_order"] != allocation["case_ids"]
                or manifest["trials_per_case"] != allocation["trials_per_case"]
            ):
                raise ValueError
            own = list((self.project / "src/supportops_agents").rglob("*.py"))
            own += [
                self.project / name
                for name in (
                    "scripts/campaign_ledger.py",
                    "scripts/run_live_campaign.py",
                    "scripts/run_live_groq_eval.py",
                    "agent/prompts/live-core.md",
                    "evals/live-execution.json",
                    "evals/live-campaign.json",
                    "evals/datasets/live-v1/cases.jsonl",
                    "evals/datasets/live-v1/manifest.json",
                    "evals/rubrics/live-v1/rubric.md",
                    "pyproject.toml",
                    "uv.lock",
                )
            ]
            if allocation["stage"] == "operation":
                operation_scripts = {
                    "local-operation-v1": "scripts/local_operation.py",
                    "local-revalidation-v1": "scripts/revalidation_operation.py",
                    "local-reviewed-operation-027-v1": "scripts/reviewed_operation_027.py",
                }
                script = operation_scripts.get(self.binding.campaign_id)
                if script is None:
                    raise ValueError
                own.append(self.project / script)
            shared = [
                root / name
                for name in (
                    "scripts/harness/live_free_account.py",
                    "scripts/harness/live_provider_transport.py",
                    "shared/policies/groq-free-campaign.json",
                )
            ]
            if self.binding.campaign_id == "p01-holdout-v1":
                shared.append(root / ".planning/llm-live-readiness/phases/076-p01-core-holdout-quality/AUTHORIZATION.json")
            if self.binding.campaign_id == "p01-dev-v2":
                shared.append(root / ".planning/llm-live-readiness/phases/077-p01-core-dev-candidate/AUTHORIZATION.json")
            if self.binding.campaign_id == "p01-dev-v3":
                shared.append(root / ".planning/llm-live-readiness/phases/078-p01-core-dev-candidate-v3/AUTHORIZATION.json")
            if self.binding.campaign_id == "p01-dev-v4":
                shared.append(root / ".planning/llm-live-readiness/phases/079-p01-core-dev-candidate-v4/AUTHORIZATION.json")
            if self.binding.campaign_id == "p01-dev-v5":
                shared.append(root / ".planning/llm-live-readiness/phases/080-p01-core-dev-candidate-v5/AUTHORIZATION.json")
            if self.binding.campaign_id == "p01-diag-v1":
                shared.append(root / ".planning/llm-live-readiness/phases/081-p01-core-diagnostic/AUTHORIZATION.json")
            if self.binding.campaign_id == "p01-records-dev-v1":
                own += [self.project / "evals/datasets/records-dev-v1" / name for name in ("cases.jsonl", "records.json")]
                shared.append(root / ".planning/llm-live-readiness/phases/082-p01-records-dev/AUTHORIZATION.json")
            if self.binding.campaign_id == "p01-records-dev-v2":
                own += [self.project / "evals/datasets/records-dev-v2" / name for name in ("cases.jsonl", "records.json")]
                shared.append(root / ".planning/llm-live-readiness/phases/083-p01-records-dev-v2/AUTHORIZATION.json")
            if self.binding.campaign_id == "p01-records-dev-v3":
                own += [self.project / "evals/datasets/records-dev-v3" / name for name in ("cases.jsonl", "records.json")]
                shared.append(root / ".planning/llm-live-readiness/phases/084-p01-records-dev-v3/AUTHORIZATION.json")
            if self.binding.campaign_id == "p01-records-dev-v4":
                own += [self.project / "evals/datasets/records-dev-v4" / name for name in ("cases.jsonl", "records.json")]
                shared.append(root / ".planning/llm-live-readiness/phases/085-p01-records-dev-v4/AUTHORIZATION.json")
            if self.binding.campaign_id == "p01-records-dev-v5":
                own += [self.project / "evals/datasets/records-dev-v5" / name for name in ("cases.jsonl", "records.json")]
                shared.append(root / ".planning/llm-live-readiness/phases/086-p01-records-dev-v5/AUTHORIZATION.json")
            if self.binding.campaign_id == "p01-records-dev-v6":
                own += [self.project / "evals/datasets/records-dev-v6" / name for name in ("cases.jsonl", "records.json")]
                shared.append(root / ".planning/llm-live-readiness/phases/087-p01-records-dev-v6/AUTHORIZATION.json")
            if self.binding.campaign_id == "p01-records-dev-v7":
                own += [self.project / "evals/datasets/records-dev-v7" / name for name in ("cases.jsonl", "records.json")]
                shared.append(root / ".planning/llm-live-readiness/phases/089-p01-records-dev-v7/AUTHORIZATION.json")
            if self.binding.campaign_id == "p01-wish-question-v1":
                own += [self.project / name for name in ("scripts/wish_question.py", "evals/datasets/wish-question-v1/cases.jsonl")]
                shared.append(root / ".planning/llm-live-readiness/phases/093-p01-wish-question/AUTHORIZATION.json")
            if self.binding.campaign_id == "p01-wish-question-v2":
                own += [self.project / name for name in ("scripts/wish_question.py", "evals/datasets/wish-question-v2/cases.jsonl")]
                shared.append(root / ".planning/llm-live-readiness/phases/095-p01-wish-question-2/AUTHORIZATION.json")
            if self.binding.campaign_id == "p01-holdout-v2":
                own.append(self.project / "evals/datasets/holdout-v2/seal.json")
                shared.append(root / ".planning/llm-live-readiness/phases/091-p01-holdout-v2/AUTHORIZATION.json")
            if self.binding.campaign_id == "p01-framework-smoke-v3":
                own.append(self.project / "scripts/framework_smoke.py")
                shared.append(root / ".planning/llm-live-readiness/phases/069-p01-framework-smoke-completion/AUTHORIZATION.json")
            expected = {path.relative_to(root).as_posix(): path for path in own + shared}
            if set(manifest["files_sha256"]) != set(expected):
                raise ValueError
            for name, path in expected.items():
                if (
                    path.is_symlink()
                    or not path.resolve().is_relative_to(root.resolve())
                    or hashlib.sha256(path.read_bytes()).hexdigest()
                    != manifest["files_sha256"][name]
                ):
                    raise ValueError
            for repository, paths in ((self.project, own), (root, shared)):
                relative = [path.relative_to(repository).as_posix() for path in paths]
                for command in (
                    ["git", "ls-files", "--error-unmatch", "--", *relative],
                    ["git", "diff", "--quiet", "HEAD", "--", *relative],
                ):
                    if subprocess.run(
                        command, cwd=repository, capture_output=True, timeout=10
                    ).returncode:
                        raise ValueError
            relative = [path.relative_to(self.project).as_posix() for path in own]
            if subprocess.run(
                ["git", "diff", "--quiet", candidate, "HEAD", "--", *relative],
                cwd=self.project,
                capture_output=True,
                timeout=10,
            ).returncode:
                raise ValueError
            ledger_path = self.project / "artifacts/evals/live/ledger.sqlite"
            with closing(
                sqlite3.connect(ledger_path.resolve().as_uri() + "?mode=ro", uri=True)
            ) as db:
                db.row_factory = sqlite3.Row
                latest = {}
                for row in db.execute("SELECT * FROM events ORDER BY sequence"):
                    latest[(row["campaign_id"], row["case_id"], row["trial"])] = row
            reservation = latest[
                (self.binding.campaign_id, self.binding.case_id, self.binding.trial)
            ]
            if (
                reservation["event"] != "reserved"
                or (
                    reservation["reserved_calls"],
                    reservation["reserved_input_tokens"],
                    reservation["reserved_output_tokens"],
                )
                != (4, 8192, 1024)
                or Decimal(reservation["reserved_cost_usd"]) < Decimal("0.0009216")
            ):
                raise ValueError
            if sum(row["reserved_calls"] for row in latest.values()) > 1788:
                raise ValueError
            if (
                sum(
                    row["actual_input_tokens"]
                    if row["actual_input_tokens"] is not None
                    else row["reserved_input_tokens"]
                    for row in latest.values()
                )
                > 1523712
                or sum(
                    row["actual_output_tokens"]
                    if row["actual_output_tokens"] is not None
                    else row["reserved_output_tokens"]
                    for row in latest.values()
                )
                > 190464
                or sum(
                    Decimal(
                        row["actual_cost_usd"]
                        if row["actual_cost_usd"] is not None
                        else row["reserved_cost_usd"]
                    )
                    for row in latest.values()
                )
                > Decimal("0.1714176")
            ):
                raise ValueError
            if (
                sum(row["campaign_id"] == self.binding.campaign_id for row in latest.values())
                > allocation["max_trials"]
            ):
                raise ValueError
            usage_path = self.project / "artifacts/evals/live/provider-usage.sqlite"
            if usage_path.exists():
                with closing(
                    sqlite3.connect(usage_path.resolve().as_uri() + "?mode=ro", uri=True)
                ) as db:
                    if db.execute(
                        "SELECT 1 FROM usage_events WHERE campaign=? AND case_id=? AND trial=? LIMIT 1",
                        (self.binding.campaign_id, self.binding.case_id, self.binding.trial),
                    ).fetchone():
                        raise ValueError
        except Exception:
            raise BoundaryError("guard_denied") from None

    def _read(self, wait: int = 35, late: str = "provider_timeout_uncertain") -> dict[str, Any]:
        replies = queue.Queue(maxsize=1)

        def read_one():
            try:
                replies.put(self.process.stdout.readline(131073))
            except Exception:
                replies.put(b"")

        threading.Thread(target=read_one, daemon=True).start()
        try:
            line = replies.get(timeout=wait)
        except queue.Empty:
            self.close()
            raise BoundaryError(late) from None
        if not line.endswith(b"\n") or len(line) > 131072:
            self.close()
            raise BoundaryError("protocol_failure")
        try:
            result = json.loads(line.decode("utf-8", errors="strict"))
        except (ValueError, UnicodeError):
            self.close()
            raise BoundaryError("protocol_failure") from None
        if not isinstance(result, dict):
            self.close()
            raise BoundaryError("protocol_failure")
        return result

    def _start(self):
        if self.stopped:
            raise BoundaryError("workflow_stopped")
        root = self.project.parents[1]
        allowed_env = (
            "PATH",
            "SystemRoot",
            "WINDIR",
            "TEMP",
            "TMP",
            "USERPROFILE",
            "APPDATA",
            "LOCALAPPDATA",
        )
        env = {name: os.environ[name] for name in allowed_env if name in os.environ}
        env.update(LLM_MODE="live", PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
        self.process = subprocess.Popen(
            [
                sys.executable,
                "-u",
                str(root / "scripts/harness/live_provider_transport.py"),
                "--project",
                "p01",
            ],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            env=env,
        )
        # Startup lists the model catalog with each key, up to 3 tries of 4 s per key, before any model call.
        ready = self._read(START_WAIT_SECONDS, "transport_start_timeout")
        if ready.get("protocol_version") != 1 or ready.get("status") != "ready":
            self.close()
            raise BoundaryError("guard_denied", ready)

    def request(self, envelope: dict[str, Any]) -> dict[str, Any]:
        if self.stopped:
            raise BoundaryError("workflow_stopped")
        if (envelope.get("campaign_id"), envelope.get("case_id"), envelope.get("trial")) != (
            self.binding.campaign_id,
            self.binding.case_id,
            self.binding.trial,
        ):
            self.close()
            raise BoundaryError("guard_denied")
        try:
            if (
                set(envelope)
                != {
                    "operation",
                    "campaign_id",
                    "case_id",
                    "trial",
                    "call_index",
                    "payload",
                    "timeout_seconds",
                }
                or envelope["operation"] != "complete"
                or type(envelope["call_index"]) is not int
                or envelope["call_index"] != self.next_index
                or not 1 <= self.next_index <= 4
                or envelope["timeout_seconds"] != 20
            ):
                raise BoundaryError("guard_denied")
            input_bound(envelope["payload"])
            line = (
                json.dumps(
                    envelope, ensure_ascii=False, separators=(",", ":"), allow_nan=False
                ).encode("utf-8")
                + b"\n"
            )
            if len(line) > 131072:
                raise BoundaryError("request_schema")
            if self.process is None:
                self._start()
            self.next_index += 1
            self.process.stdin.write(line)
            self.process.stdin.flush()
            result = self._read()
            if result.get("status") != "ok":
                self.close()
            return result
        except BoundaryError:
            self.close()
            raise
        except (KeyboardInterrupt, SystemExit):
            self.close()
            raise
        except Exception:
            self.close()
            raise BoundaryError("provider_timeout_uncertain") from None

    def close(self):
        self.stopped = True
        if self.process is not None:
            if self.process.stdin:
                with suppress(OSError):
                    self.process.stdin.close()
            try:
                self.process.wait(timeout=1)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=2)
            if self.process.stdout:
                with suppress(OSError):
                    self.process.stdout.close()
