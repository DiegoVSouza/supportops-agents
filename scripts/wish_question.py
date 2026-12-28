"""One single-use classifier test: does listing wishes find contradictions better than judging them? (phases 086 and 087)

Each ledger trial holds four classifier calls: two phrases, each with the current and the new question, order alternated.
Invalid model JSON is an error of that question; any other provider failure stops the run and nothing is replayed. Model text stays in the git-ignored `answers.jsonl`.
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
from scripts.campaign_ledger import CampaignLease, CampaignLedger  # noqa: E402
from scripts.openrouter_transport import OpenRouterTransport, Spend, read_key  # noqa: E402
from supportops_agents.accounted_live import MODEL, BoundaryError, build_payload, input_bound, validate_output  # noqa: E402
from supportops_agents.records import CLASSIFIER_STEP, WISHES_STEP, settled_category, wishes_conflict  # noqa: E402

CAMPAIGN = "p01-wish-question-v2"
AUTHORIZATION_ID = "p01-wish-question-096-v1"
AUTHORIZATION = ".planning/llm-live-readiness/phases/096-p01-wish-question-openrouter/AUTHORIZATION.json"
CASES = ROOT / "evals/datasets/wish-question-v2/cases.jsonl"
QUESTIONS = {"current": CLASSIFIER_STEP, "wishes": WISHES_STEP}
OUT = ROOT / "artifacts/evals/live" / CAMPAIGN
GAP_SECONDS = 5
MAX_CALLS = 128
PAID_CAP_USD = Decimal("0.10")
SPEND = ROOT / "artifacts/evals/live/openrouter-spend.jsonl"


def groups() -> dict[str, list[dict]]:
    found: dict[str, list[dict]] = {}
    for row in ex.read_jsonl(CASES):
        found.setdefault(row["case_id"], []).append(row)
    return found


def plan(rows: list[dict]) -> list[tuple[dict, str]]:
    first, second = rows
    return [(first, "current"), (first, "wishes"), (second, "wishes"), (second, "current")]


def payload(text: str, question: str) -> dict:
    ticket = {"subject": "Synthetic support request", "description": text}
    return build_payload("classifier", {"ticket": ticket, "next_step": QUESTIONS[question]}, project=ROOT)


def guard_files() -> dict[str, Path]:
    own = sorted((ROOT / "src/supportops_agents").rglob("*.py")) + [ROOT / name for name in ex.GUARD_OWN]
    own += [ROOT / "scripts/wish_question.py", ROOT / "scripts/openrouter_transport.py", CASES]
    shared = [LAB / name for name in (*ex.GUARD_SHARED, AUTHORIZATION)]
    return {path.relative_to(LAB).as_posix(): path for path in own + shared}


def freeze() -> dict:
    for repository in (ROOT, LAB):
        paths = [str(p) for p in guard_files().values() if p.is_relative_to(ROOT) == (repository == ROOT)]
        ex.git(repository, "ls-files", "--error-unmatch", "--", *paths)
        ex.git(repository, "diff", "--quiet", "HEAD", "--", *paths)
    manifest = {
        "authorization_id": AUTHORIZATION_ID, "campaign_id": CAMPAIGN, "candidate_commit": ex.git(ROOT, "rev-parse", "HEAD"),
        "stage": "development", "sampling_order": list(groups()), "trials_per_case": 1, "model": MODEL, "max_provider_calls": MAX_CALLS,
        "provider": "openrouter", "upstream_provider": "groq", "max_paid_usd": str(PAID_CAP_USD),
        "files_sha256": {name: hashlib.sha256(path.read_bytes()).hexdigest() for name, path in guard_files().items()}, "frozen_at": ex.utc_now()}
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "manifest.json").open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    return manifest


def verify_frozen() -> None:
    """The run uses exactly the frozen files and the committed authorization of the owner."""
    manifest = json.loads((OUT / "manifest.json").read_text(encoding="utf-8"))
    hashes = {name: hashlib.sha256(path.read_bytes()).hexdigest() for name, path in guard_files().items()}
    allowed = json.loads((LAB / AUTHORIZATION).read_text(encoding="utf-8"))
    ex.git(ROOT, "diff", "--quiet", "HEAD", "--", str(OUT / "manifest.json"))
    if (manifest["files_sha256"] != hashes or manifest["authorization_id"] != AUTHORIZATION_ID or allowed["authorization_id"] != AUTHORIZATION_ID
            or allowed["campaign"] != CAMPAIGN or allowed["max_attempts"] != MAX_CALLS or Decimal(allowed["authorized_paid_spend_usd"]) != PAID_CAP_USD):
        raise ex.ExecutionBlocked("frozen_files_changed")


def decode(result: dict, sent: dict) -> dict | None:
    """The classifier output, or None when the provider answered but the model broke the contract."""
    usage = result.get("usage") or {}
    if result.get("model") != MODEL or usage.get("input_tokens", 10**9) > input_bound(sent) or usage.get("output_tokens", 10**9) > 256:
        raise ex.ExecutionBlocked("accounting")
    try:
        return validate_output("classifier", json.loads(result["content"])) if result.get("finish_reason") == "stop" else None
    except (BoundaryError, KeyError, TypeError, ValueError):
        return None


def ask(rows: list[dict], transport) -> tuple[list[dict], str | None]:
    """The answers of one trial and the attempt whose JSON the provider rejected. After a rejection the transport is closed."""
    answers = []
    for index, (row, question) in enumerate(plan(rows), 1):
        sent = payload(row["input"], question)
        result = transport.request({"operation": "complete", "campaign_id": CAMPAIGN, "case_id": row["case_id"], "trial": 1,
                                    "call_index": index, "payload": sent, "timeout_seconds": 20})
        if (result.get("http_status"), result.get("provider_error_code")) == (400, "json_validate_failed") and result.get("attempt_id"):
            answers.append({"phrase_id": row["phrase_id"], "question": question, "output": None})
            return answers, result["attempt_id"]
        if result.get("status") != "ok":
            raise ex.ExecutionBlocked(ex.safe_reason(BoundaryError(str(result.get("reason")), result)))
        answers.append({"phrase_id": row["phrase_id"], "question": question, "output": decode(result, sent)})
    return answers, None


def judged(output: dict[str, dict | None], rows: dict[str, dict]) -> dict:
    """Counts and phrase ids of one set of answers. An invalid output is wrong in every count."""
    true = {p for p in output if rows[p]["contradiction"]}
    hit = {p for p in output if (wishes_conflict(output[p]["summary"], rows[p]["input"]) if output[p] else not rows[p]["contradiction"])}
    return {"found": len(hit & true), "false_conflicts": len(hit - true), "missed_ids": sorted(true - hit), "false_ids": sorted(hit - true),
            "escalated": sum(bool(o and o["escalate"]) for o in output.values()), "invalid_output_ids": [p for p, o in output.items() if not o],
            "wrong_category_ids": [p for p, o in output.items() if not o or settled_category(o["category"], rows[p]["input"]) not in rows[p]["categories"]]}


def score(answers: list[dict]) -> dict:
    """Counts and phrase ids only, against the criteria written in phase 087 before the phrases."""
    rows = {row["phrase_id"]: row for found in groups().values() for row in found}
    given = {(a["phrase_id"], a["question"]): a["output"] for a in answers}
    both = sorted(p for p in rows if all((p, q) in given for q in QUESTIONS))
    true = [p for p in both if rows[p]["contradiction"]]
    report: dict = {"campaign_id": CAMPAIGN, "phrases_answered_by_both": len(both), "contradictions": len(true), "others": len(both) - len(true)}
    for question in QUESTIONS:
        report[question] = judged({p: given[p, question] for p in both}, rows)
    alone = {p for p in both if wishes_conflict("", rows[p]["input"])}
    report["code_alone"] = {"found": len(alone & set(true)), "false_conflicts": len(alone - set(true))}
    old, new = report["current"], report["wishes"]
    report["criteria"] = {
        "enough_phrases": len(both) >= 48, "finds_80_percent": new["found"] >= 0.8 * len(true) and bool(true), "finds_5_more": new["found"] >= old["found"] + 5,
        "at_most_2_false": new["false_conflicts"] <= 2, "at_most_1_more_escalation": new["escalated"] <= old["escalated"] + 1,
        "at_most_2_more_wrong_categories": len(new["wrong_category_ids"]) <= len(old["wrong_category_ids"]) + 2}
    report["adopt"] = all(report["criteria"].values())
    return report


def run(transport_for, ledger: CampaignLedger, out: Path, usage_reader, paid=lambda: Decimal(0), sleep=time.sleep) -> dict:
    if ledger.reserved_trials() or (out / "answers.jsonl").exists():
        raise ex.ExecutionBlocked("campaign_already_started_no_replay")
    totals, calls, reason = [0, 0], 0, None
    for position, (case_id, rows) in enumerate(groups().items()):
        if position:
            sleep(GAP_SECONDS)
        ledger.reserve(case_id=case_id, trial=1, input_tokens=8192, output_tokens=1024, estimated_cost_usd=ex.TRIAL_COST, caps=ex.LEDGER_CAPS, calls=4)
        transport = None
        try:
            transport = transport_for(case_id)
            answers, rejected = ask(rows, transport)
            used = usage_reader(case_id, rejected) if rejected else usage_reader(case_id)
            if used["calls"] != len(answers):
                raise ex.ExecutionBlocked("usage_mismatch")
        except Exception as error:
            reason = ex.safe_reason(error)
            ledger.complete(case_id=case_id, trial=1, input_tokens=None, output_tokens=None, actual_cost_usd=None, outcome="stopped", error_class=reason)
            break
        finally:
            if transport is not None:
                transport.close()
        for answer in answers:
            ex.append_jsonl(out / "answers.jsonl", answer)
        calls += used["calls"]
        totals = [totals[0] + used["input_tokens"], totals[1] + used["output_tokens"]]
        # The usage of a rejected call is unknown: the ledger then keeps the whole reservation.
        ledger.complete(case_id=case_id, trial=1, input_tokens=None if rejected else used["input_tokens"], output_tokens=None if rejected else used["output_tokens"],
                        actual_cost_usd=None if rejected else ex.cost_of(used["input_tokens"], used["output_tokens"]),
                        outcome="graded" if rejected else "ok", error_class="output_schema" if rejected else None)
        print(json.dumps({"case_id": case_id, "calls": calls}), flush=True)
    report = {**score(ex.read_jsonl(out / "answers.jsonl")), "status": "COMPLETE" if reason is None else "INCOMPLETE", "stop_reason": reason,
              "calls_in_finished_trials": calls, "input_tokens": totals[0], "output_tokens": totals[1], "paid_usd_upper_bound": str(paid())}
    report["adopt"] = report["adopt"] and reason is None
    (out / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8", newline="\n")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--freeze", action="store_true")
    mode.add_argument("--execute-paid", action="store_true")
    args = parser.parse_args()
    if args.freeze:
        print(json.dumps({"status": "FROZEN", "candidate_commit": freeze()["candidate_commit"]}))
        return 0
    if os.getenv("LLM_MODE") != "live":
        raise ex.ExecutionBlocked("explicit_live_mode_required")
    from live_free_account import machine_lease

    verify_frozen()
    spend = Spend(SPEND, CAMPAIGN, PAID_CAP_USD, MAX_CALLS)
    transport = OpenRouterTransport(read_key(LAB / ".env"), spend)
    transport.preflight()

    ledger = CampaignLedger(ROOT / "artifacts/evals/live/ledger.sqlite", campaign_id=CAMPAIGN)
    if ledger.totals()["requests"] + 4 * len(groups()) > ex.LEDGER_CAPS["requests"]:
        raise ex.ExecutionBlocked("capacity")
    with machine_lease(LAB / ".runtime/llm-live-readiness/campaign.lock"), CampaignLease(ROOT / "artifacts/evals/live/campaign.lock", campaign_id=CAMPAIGN):
        report = run(lambda _case: transport, ledger, OUT, spend.usage, spend.spent)
    print(json.dumps(report))
    return 0 if report["status"] == "COMPLETE" else 2


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ex.ExecutionBlocked, BoundaryError, OSError, subprocess.SubprocessError) as error:
        print(json.dumps({"status": "INCOMPLETE", "reason": ex.safe_reason(error)}))
        raise SystemExit(2)
