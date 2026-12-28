"""Paid model calls through OpenRouter, pinned to Groq, for one authorized campaign at a time (root phases 096 to 100).

The worst cost of a call is written to an append-only spend file before it is sent. No request text, model text or key is ever written.
"""

from __future__ import annotations

import json
import re
import time
import uuid
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, Request, build_opener

from supportops_agents.accounted_live import CHECK_BYTES, CHECK_FORMAT, CHECK_OUTPUT, MODEL, BoundaryError, conflict_bound, input_bound

API = "https://openrouter.ai/api/v1/"
UPSTREAM = "Groq"
MAX_PRICE = {"prompt": Decimal("0.20"), "completion": Decimal("0.40")}  # USD per million tokens


def worst_call(max_price: dict[str, Decimal]) -> Decimal:
    return (2048 * max_price["prompt"] + 256 * max_price["completion"]) / 1000000


WORST_CALL = worst_call(MAX_PRICE)
WORST_CHECK = (CHECK_BYTES * MAX_PRICE["prompt"] + CHECK_OUTPUT * MAX_PRICE["completion"]) / 1000000


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def send_https(request: Request, timeout: float):
    return build_opener(NoRedirect()).open(request, timeout=timeout)


def read_key(env_file: Path) -> str:
    for line in env_file.read_text(encoding="utf-8-sig").splitlines():
        name, separator, value = line.partition("=")
        if separator and name.strip() == "OPENROUTER_API_KEY" and value.strip().strip("\"'"):
            return value.strip().strip("\"'")
    raise BoundaryError("credential")


def wire(payload: dict, model: str = MODEL, max_price: dict[str, Decimal] = MAX_PRICE) -> bytes:
    if input_bound(payload) > 2048:
        raise BoundaryError("request_schema")
    return pinned(payload, model, max_price)


def pinned(payload: dict, model: str, max_price: dict[str, Decimal]) -> bytes:
    """Groq only, no fallback, price capped. The caller has already bounded the request."""
    routing = {"only": ["groq"], "allow_fallbacks": False, "require_parameters": True, "max_price": {k: float(v) for k, v in max_price.items()}}
    body = {**payload, "model": model, "stream": False, "provider": routing}
    body["max_tokens"] = body.pop("max_completion_tokens")
    return json.dumps(body, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")


def is_check(payload: dict) -> bool:
    return payload.get("response_format") == CHECK_FORMAT


def wire_agent(payload: dict, model: str, max_price: dict[str, Decimal]) -> bytes:
    """A request of the whole agent: a worker, or the separate contradiction question with its own bound."""
    if not is_check(payload):
        return wire(payload, model, max_price)
    conflict_bound(payload)
    return pinned(payload, model, max_price)


def worst_agent(payload: dict) -> Decimal:
    return WORST_CHECK if is_check(payload) else WORST_CALL


def rejected_json(error: object) -> bool:
    """True only when the upstream provider says that the model wrote invalid JSON."""
    metadata = error.get("metadata") if isinstance(error, dict) else None
    if not isinstance(metadata, dict) or error.get("code") != 400:
        return False
    raw = metadata.get("raw")
    try:
        raw = json.loads(raw) if isinstance(raw, str) else raw
    except ValueError:
        raw = None
    inner = raw.get("error") if isinstance(raw, dict) else None
    return "json_validate_failed" in (metadata.get("provider_code"), inner.get("code") if isinstance(inner, dict) else None)


def provider_code(error: object) -> str | None:
    """The provider's own error code, kept only when it is a plain identifier; never its message."""
    metadata = error.get("metadata") if isinstance(error, dict) else None
    metadata = metadata if isinstance(metadata, dict) else {}
    raw = metadata.get("raw")
    try:
        raw = json.loads(raw) if isinstance(raw, str) else raw
    except ValueError:
        raw = None
    inner = raw.get("error") if isinstance(raw, dict) else None
    inner = inner if isinstance(inner, dict) else {}
    found = next((c for c in (metadata.get("provider_code"), inner.get("code"), inner.get("type")) if c), None)
    return None if found is None else found if isinstance(found, str) and re.fullmatch(r"[a-z][a-z0-9_]{0,63}", found) else "OTHER"


class Spend:
    """Append-only paid spend. A call without a known cost keeps its worst cost."""

    def __init__(self, path: Path, campaign: str, cap_usd: Decimal, max_calls: int, worst: Decimal = WORST_CALL):
        self.path, self.campaign, self.cap, self.max_calls, self.worst = path, campaign, cap_usd, max_calls, worst

    def rows(self) -> list[dict]:
        if not self.path.exists():
            return []
        return [row for row in map(json.loads, self.path.read_text(encoding="utf-8").splitlines()) if row["campaign"] == self.campaign]

    def spent(self) -> Decimal:
        costs: dict[str, Decimal] = {}
        for row in self.rows():
            if row["cost_usd"] is not None:
                costs[row["attempt_id"]] = Decimal(row["cost_usd"])
        return sum(costs.values(), Decimal(0))

    def write(self, **row) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8", newline="\n") as stream:
            stream.write(json.dumps({"campaign": self.campaign, **row, "at": datetime.now(UTC).isoformat()}) + "\n")

    def reserve(self, case_id: str, call_index: int, worst: Decimal | None = None) -> str:
        worst = self.worst if worst is None else worst
        reserved = [row for row in self.rows() if row["event"] == "reserved"]
        if any((row["case_id"], row["call_index"]) == (case_id, call_index) for row in reserved):
            raise BoundaryError("attempt_already_reserved_or_completed")
        if len(reserved) >= self.max_calls or self.spent() + worst > self.cap:
            raise BoundaryError("cumulative_account_or_project_cap")
        attempt = uuid.uuid4().hex
        self.write(event="reserved", attempt_id=attempt, case_id=case_id, call_index=call_index, cost_usd=str(worst))
        return attempt

    def usage(self, case_id: str, rejected: str | None = None) -> dict[str, int]:
        """Provider usage of one case. Every call must be settled, except the one whose JSON was rejected."""
        rows = [row for row in self.rows() if row["case_id"] == case_id]
        done = [row for row in rows if row["event"] == "completed" and row["status"] == "ok"]
        bad = [row["attempt_id"] for row in rows if row["event"] == "completed" and row["status"] != "ok"]
        calls = sum(row["event"] == "reserved" for row in rows)
        if bad != ([rejected] if rejected else []) or calls != len(done) + len(bad):
            raise BoundaryError("accounting")
        return {"calls": calls, "input_tokens": sum(r["input_tokens"] for r in done), "output_tokens": sum(r["output_tokens"] for r in done)}


class OpenRouterTransport:
    provenance = "live"

    def __init__(self, key: str, spend: Spend, *, model: str = MODEL, max_price: dict[str, Decimal] = MAX_PRICE, encode=wire, worst=None, send=send_https):
        self._key, self.spend, self._send, self.model, self.max_price, self._encode, self._worst = key, spend, send, model, max_price, encode, worst

    def _headers(self) -> dict[str, str]:
        return {"Authorization": "Bearer " + self._key, "Content-Type": "application/json", "Accept": "application/json"}

    def preflight(self) -> dict:
        """Metadata only, no model call: the key has balance and Groq serves the model within the price limit."""
        try:
            read = {}
            for path in ("key", "credits", f"models/{self.model}/endpoints"):
                with self._send(Request(API + path, headers=self._headers()), 20) as response:
                    read[path] = json.loads(response.read(2000000))["data"]
            left = Decimal(str(read["credits"]["total_credits"])) - Decimal(str(read["credits"]["total_usage"]))
            limit = read["key"].get("limit_remaining")
            left = left if limit is None else min(left, Decimal(str(limit)))
            served = [e for e in read[f"models/{self.model}/endpoints"]["endpoints"] if e["provider_name"] == UPSTREAM and e.get("status") == 0]
            fits = any(all(Decimal(e["pricing"][k]) * 1000000 <= v for k, v in self.max_price.items()) for e in served)
        except (OSError, ValueError, KeyError, TypeError, InvalidOperation):
            raise BoundaryError("transport") from None
        if left < self.spend.cap:
            raise BoundaryError("quota")
        if not fits:
            raise BoundaryError("model_access")
        return {"status": "PASS", "upstream": UPSTREAM}

    def request(self, envelope: dict) -> dict:
        body = self._encode(envelope["payload"], self.model, self.max_price)
        worst = self._worst(envelope["payload"]) if self._worst else self.spend.worst
        attempt = self.spend.reserve(envelope["case_id"], envelope["call_index"], worst)
        settle = {"event": "completed", "attempt_id": attempt, "case_id": envelope["case_id"], "call_index": envelope["call_index"]}
        started, status, result = time.monotonic(), 200, None
        try:
            try:
                with self._send(Request(API + "chat/completions", data=body, headers=self._headers(), method="POST"), envelope["timeout_seconds"]) as response:
                    result = json.loads(response.read(2000000))
            except HTTPError as error:
                status = error.code
                with error:
                    result = json.loads(error.read(65536))
        except (OSError, ValueError):
            result = None
        result = result if isinstance(result, dict) else {}
        choices = result.get("choices")
        choice = choices[0] if isinstance(choices, list) and choices and isinstance(choices[0], dict) else {}
        error = result.get("error") or choice.get("error")
        if status != 200 or error or not choice:
            if rejected_json(error):
                self.spend.write(**settle, status="model_json_rejected", http_status=status, cost_usd=None)
                return {"status": "INCOMPLETE", "reason": "output_schema", "http_status": 400, "provider_error_code": "json_validate_failed", "attempt_id": attempt}
            code = error.get("code") if isinstance(error, dict) and type(error.get("code")) is int else status
            reason = {400: "request_schema", 401: "credential", 402: "quota", 403: "credential", 404: "model_access", 429: "rate_limit"}.get(code, "transport")
            self.spend.write(**settle, status=reason, http_status=code, provider_error_code=provider_code(error), cost_usd=None)
            return {"status": "INCOMPLETE", "reason": reason, "http_status": code, "attempt_id": attempt}
        try:
            usage = result["usage"]
            tokens = {"input_tokens": usage["prompt_tokens"], "output_tokens": usage["completion_tokens"]}
            cost = Decimal(str(usage["cost"]))
            if any(type(value) is not int or value < 0 for value in tokens.values()) or not 0 <= cost <= worst:
                raise ValueError
        except (KeyError, TypeError, ValueError, InvalidOperation):
            self.spend.write(**settle, status="accounting", http_status=200, cost_usd=None)
            return {"status": "INCOMPLETE", "reason": "accounting", "attempt_id": attempt}
        served = result.get("provider") == UPSTREAM and str(result.get("model", "")).startswith(self.model)
        self.spend.write(**settle, status="ok" if served else "model_access", http_status=200, cost_usd=str(cost), **tokens)
        if not served:
            return {"status": "INCOMPLETE", "reason": "model_access", "attempt_id": attempt}
        message = choice.get("message") or {}
        return {"status": "ok", "model": self.model, "content": message.get("content") or "", "finish_reason": choice.get("finish_reason"),
                "attempt_id": attempt, "usage": tokens, "latency_ms": round((time.monotonic() - started) * 1000, 3)}

    def close(self) -> None:
        """Nothing stays open between calls."""
