"""One single-use test: can the separate question also say when a human is needed? (phases 096 and 097)

One variant answers 128 phrases once. Each call is one ledger trial. An HTTP 400 is an error for both answers, at most 3 times; any other
provider failure stops the run and nothing is replayed. Model text stays in the git-ignored `answers.jsonl`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT.parents[1]
for entry in (ROOT, ROOT / "src", LAB / "scripts/harness"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

from scripts import campaign_execution as ex  # noqa: E402
from scripts import conflict_check as cc  # noqa: E402
from scripts import wish_question as wq  # noqa: E402
from scripts.campaign_ledger import CampaignBlocked, CampaignLease, CampaignLedger  # noqa: E402
from scripts.openrouter_transport import MAX_PRICE, OpenRouterTransport, Spend, pinned, read_key  # noqa: E402
from supportops_agents.accounted_live import MODEL, BoundaryError  # noqa: E402
from supportops_agents.records import must_escalate  # noqa: E402

CAMPAIGN = "p01-human-check-v2"
AUTHORIZATION_ID = "p01-human-check-103-v1"
AUTHORIZATION = ".planning/llm-live-readiness/phases/103-p01-human-check-v2/AUTHORIZATION.json"
CASES = ROOT / "evals/datasets/human-check-v1/cases.jsonl"
OUT = ROOT / "artifacts/evals/live" / CAMPAIGN
MAX_CALLS = 128
PAID_CAP_USD = Decimal("0.15")
HOLDOUT_CALLS = 210
MOST_REFUSALS = 3
CHECK_BYTES, CHECK_OUTPUT = 3584, 1024
WORST = (CHECK_BYTES * MAX_PRICE["prompt"] + CHECK_OUTPUT * MAX_PRICE["completion"]) / 1000000

FIRST = "Decide if the customer still wants two things that cannot both happen. First list what the customer wants now, then answer."
HUMAN = """
human is true when the customer
- threatens the store with a lawyer, a court or a lawsuit,
- wants a refund above the limit or above what you may approve,
- says someone else used their card or account, or that they never bought what was charged,
- tells of danger or a threat to a person, or of private data shown to others.
human is false for any other request, even an angry one: a wrong, double or unknown fee, a normal refund, a login problem, a question about rules, or a lawyer or limit named without a threat.
Examples:
"Resolvam ou falo com meu advogado." -> true
"I see another client's address on my page." -> true
"You charged me twice, fix it!" -> false"""
assert cc.QUESTION.count(FIRST) == 1
QUESTION = cc.QUESTION.replace(FIRST, "Give two answers. First list what the customer wants now.\nconflict: does the customer still want two things that cannot both happen?\nhuman: must a person of the store handle it?") + HUMAN
FIELDS = {"wishes": "string", "conflict": "boolean", "human": "boolean"}
FORMAT = {"type": "json_schema", "json_schema": {"name": "ticket_check", "strict": True, "schema": {
    "type": "object", "properties": {name: {"type": kind} for name, kind in FIELDS.items()}, "required": list(FIELDS), "additionalProperties": False}}}


def phrases() -> dict[str, dict]:
    return {row["phrase_id"]: row for row in ex.read_jsonl(CASES)}


def check_payload(text: str) -> dict:
    return {"messages": [{"role": "system", "content": QUESTION}, {"role": "user", "content": json.dumps({"message": text}, ensure_ascii=False)}],
            "max_completion_tokens": CHECK_OUTPUT, "temperature": 0, "reasoning_effort": "medium", "include_reasoning": False, "response_format": FORMAT}


def bound(payload: dict) -> int:
    """A token is at least one byte; 384 covers the chat framing, as in the accounted boundary."""
    return len(json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")) + 384


def encode_check(payload: dict, model: str, max_price: dict[str, Decimal]) -> bytes:
    if bound(payload) > CHECK_BYTES or payload["max_completion_tokens"] != CHECK_OUTPUT:
        raise BoundaryError("request_schema")
    return pinned(payload, model, max_price)


def transport(key: str, spend_path: Path, **options) -> OpenRouterTransport:
    return OpenRouterTransport(key, Spend(spend_path, CAMPAIGN, PAID_CAP_USD, MAX_CALLS, WORST), encode=encode_check, **options)


def decode(result: dict) -> dict | None:
    """The checked output, or None when the model broke the contract."""
    try:
        found = json.loads(result["content"]) if result.get("finish_reason") == "stop" else None
    except (KeyError, TypeError, ValueError):
        return None
    good = isinstance(found, dict) and set(found) == set(FIELDS) and type(found["conflict"]) is bool and type(found["human"]) is bool
    return found if good else None


def score(answers: list[dict]) -> dict:
    """Counts and phrase IDs only, against the criteria written in phase 096 before the phrases."""
    rows, given, report = phrases(), {a["phrase_id"]: a["output"] for a in answers}, {}
    for answer in ("human", "conflict"):
        own = {p for p in given if rows[p]["group"] == answer}
        true = {p for p in own if rows[p]["expected"]}
        said = {p for p, o in given.items() if (o[answer] if o else p not in true)}
        kinds = sorted({rows[p]["kind"] for p in own})
        report[answer] = {
            "found": len(said & true), "false_own": len(said & own - true), "false_other": len(said - own),
            "missed_ids": sorted(true - said), "false_ids": sorted(said - true),
            "right_by_kind": {k: [sum((p in said) == (p in true) for p in own if rows[p]["kind"] == k), sum(rows[p]["kind"] == k for p in own)] for k in kinds},
            "passes": len(given) == len(rows) and len(said & true) >= 29 and len(said & own - true) <= 2 and len(said - own) <= 3}
    coded = {p for p in given if must_escalate(rows[p]["input"])}
    needs = {p for p in given if rows[p]["group"] == "human" and rows[p]["expected"]}
    return {"campaign_id": CAMPAIGN, "answered": len(given), "invalid_output_ids": sorted(p for p, o in given.items() if not o), **report,
            "word_rules_alone": {"found": len(coded & needs), "false": len(coded - needs)}, "passes": all(report[a]["passes"] for a in report)}


def guard_files() -> dict[str, Path]:
    paths = [LAB / name for name in cc.guard_files() if name != cc.AUTHORIZATION] + [LAB / AUTHORIZATION, ROOT / "scripts/human_check.py", CASES]
    return {path.relative_to(LAB).as_posix(): path for path in paths}


def hashes() -> dict[str, str]:
    return {name: hashlib.sha256(path.read_bytes()).hexdigest() for name, path in guard_files().items()}


def committed() -> None:
    for repository in (ROOT, LAB):
        paths = [str(p) for p in guard_files().values() if p.is_relative_to(ROOT) == (repository == ROOT)]
        ex.git(repository, "ls-files", "--error-unmatch", "--", *paths)
        ex.git(repository, "diff", "--quiet", "HEAD", "--", *paths)


def freeze() -> str:
    committed()
    commit = ex.git(ROOT, "rev-parse", "HEAD")
    manifest = {"authorization_id": AUTHORIZATION_ID, "campaign_id": CAMPAIGN, "candidate_commit": commit, "stage": "development", "model": MODEL,
                "provider": "openrouter", "upstream_provider": "groq", "max_provider_calls": MAX_CALLS, "max_paid_usd": str(PAID_CAP_USD),
                "sampling_order": list(phrases()), "files_sha256": hashes(), "frozen_at": ex.utc_now()}
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "manifest.json").open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    return commit


def verify_frozen() -> None:
    committed()
    path = str(OUT / "manifest.json")
    ex.git(ROOT, "ls-files", "--error-unmatch", "--", path)
    ex.git(ROOT, "diff", "--quiet", "HEAD", "--", path)
    manifest, allowed = json.loads(Path(path).read_text(encoding="utf-8")), json.loads((LAB / AUTHORIZATION).read_text(encoding="utf-8"))
    if manifest["files_sha256"] != hashes() or (AUTHORIZATION_ID, CAMPAIGN, MODEL, MAX_CALLS, PAID_CAP_USD) != (
            allowed["authorization_id"], allowed["campaign"], allowed["model"], allowed["max_attempts"], Decimal(allowed["authorized_paid_spend_usd"])):
        raise ex.ExecutionBlocked("frozen_files_changed")


def run(sender: OpenRouterTransport, ledger: CampaignLedger, out: Path, sleep=time.sleep) -> dict:
    if ledger.reserved_trials() or (out / "answers.jsonl").exists():
        raise ex.ExecutionBlocked("campaign_already_started_no_replay")
    answers, reason, tokens, refusals = [], None, [0, 0], 0
    for name, row in phrases().items():
        try:
            ledger.reserve(case_id=name, trial=1, input_tokens=CHECK_BYTES, output_tokens=CHECK_OUTPUT, estimated_cost_usd=ex.cost_of(CHECK_BYTES, CHECK_OUTPUT), caps=ex.LEDGER_CAPS, calls=1)
        except CampaignBlocked:
            reason = "campaign_reservation_refused"
            break
        try:
            result = sender.request({"case_id": name, "call_index": 1, "payload": check_payload(row["input"]), "timeout_seconds": 20})
            rejected = result["status"] != "ok" and result.get("http_status") == 400
            refusals += rejected
            if refusals > MOST_REFUSALS:
                raise ex.ExecutionBlocked("too_many_refusals")
            if result["status"] != "ok" and not rejected:
                raise ex.ExecutionBlocked(result["reason"])
            used = sender.spend.usage(name, result["attempt_id"] if rejected else None)
            if used["input_tokens"] > CHECK_BYTES or used["output_tokens"] > CHECK_OUTPUT:
                raise ex.ExecutionBlocked("accounting")
        except Exception as error:
            reason = ex.safe_reason(error)
            ledger.complete(case_id=name, trial=1, input_tokens=None, output_tokens=None, actual_cost_usd=None, outcome="stopped", error_class=reason)
            break
        answers.append({"phrase_id": name, "output": None if rejected else decode(result)})
        ex.append_jsonl(out / "answers.jsonl", answers[-1])
        tokens = [tokens[0] + used["input_tokens"], tokens[1] + used["output_tokens"]]
        # The ledger keeps its reference price; the real cost is in the spend file. A rejected call keeps the whole reservation.
        ledger.complete(case_id=name, trial=1, input_tokens=None if rejected else used["input_tokens"], output_tokens=None if rejected else used["output_tokens"],
                        actual_cost_usd=None if rejected else ex.cost_of(used["input_tokens"], used["output_tokens"]),
                        outcome="graded" if rejected else "ok", error_class="output_schema" if rejected else None)
        sleep(0.3)
    report = {**score(answers), "status": "COMPLETE" if reason is None else "INCOMPLETE", "stop_reason": reason, "refusals": refusals, "tokens": tokens, "paid_usd_upper_bound": str(sender.spend.spent())}
    (out / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8", newline="\n")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--freeze", action="store_true")
    mode.add_argument("--execute-paid", action="store_true")
    if parser.parse_args().freeze:
        print(json.dumps({"status": "FROZEN", "candidate_commit": freeze()}))
        return 0
    if os.getenv("LLM_MODE") != "live":
        raise ex.ExecutionBlocked("explicit_live_mode_required")
    from live_free_account import machine_lease

    verify_frozen()
    sender = transport(read_key(LAB / ".env"), wq.SPEND)
    sender.preflight()
    ledger = CampaignLedger(ROOT / "artifacts/evals/live/ledger.sqlite", campaign_id=CAMPAIGN)
    if ledger.totals()["requests"] + MAX_CALLS + HOLDOUT_CALLS > ex.LEDGER_CAPS["requests"]:
        raise ex.ExecutionBlocked("capacity")
    with machine_lease(LAB / ".runtime/llm-live-readiness/campaign.lock"), CampaignLease(ROOT / "artifacts/evals/live/campaign.lock", campaign_id=CAMPAIGN):
        report = run(sender, ledger, OUT)
    print(json.dumps(report))
    return 0 if report["status"] == "COMPLETE" else 2


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ex.ExecutionBlocked, BoundaryError, OSError, subprocess.SubprocessError) as error:
        print(json.dumps({"status": "INCOMPLETE", "reason": ex.safe_reason(error)}))
        raise SystemExit(2)
