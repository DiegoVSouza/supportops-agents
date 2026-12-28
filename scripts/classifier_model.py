"""One single-use test: does a larger model find contradictions with the current classifier question? (phase 088)

Each phrase is one ledger trial with one call. Invalid model JSON is an error of the model; any other provider failure stops the run.
Nothing is replayed. Model text stays in the git-ignored `answers.jsonl`.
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
from scripts import wish_question as wq  # noqa: E402
from scripts.campaign_ledger import CampaignLease, CampaignLedger  # noqa: E402
from scripts.openrouter_transport import OpenRouterTransport, Spend, read_key, worst_call  # noqa: E402
from supportops_agents.accounted_live import BoundaryError, input_bound, validate_output  # noqa: E402

CAMPAIGN = "p01-classifier-model-v1"
MODEL = "openai/gpt-oss-120b"
MAX_PRICE = {"prompt": Decimal("0.35"), "completion": Decimal("0.75")}  # USD per million tokens
MAX_CALLS = 64
PAID_CAP_USD = Decimal("0.10")
AUTHORIZATION_ID = "p01-classifier-model-097-v1"
AUTHORIZATION = ".planning/llm-live-readiness/phases/097-p01-classifier-model/AUTHORIZATION.json"
BASELINE = ROOT / "artifacts/evals/live/p01-wish-question-v2/report.json"
OUT = ROOT / "artifacts/evals/live" / CAMPAIGN


def phrases() -> dict[str, dict]:
    return {row["phrase_id"]: row for found in wq.groups().values() for row in found}


def guard_files() -> dict[str, Path]:
    names = [name for name in wq.guard_files() if name != wq.AUTHORIZATION]
    paths = [LAB / name for name in names] + [LAB / AUTHORIZATION, ROOT / "scripts/classifier_model.py", ROOT / "scripts/campaign_execution.py", BASELINE]
    return {path.relative_to(LAB).as_posix(): path for path in paths}


def hashes() -> dict[str, str]:
    return {name: hashlib.sha256(path.read_bytes()).hexdigest() for name, path in guard_files().items()}


def freeze() -> str:
    for repository in (ROOT, LAB):
        paths = [str(p) for p in guard_files().values() if p.is_relative_to(ROOT) == (repository == ROOT)]
        ex.git(repository, "ls-files", "--error-unmatch", "--", *paths)
        ex.git(repository, "diff", "--quiet", "HEAD", "--", *paths)
    commit = ex.git(ROOT, "rev-parse", "HEAD")
    manifest = {"authorization_id": AUTHORIZATION_ID, "campaign_id": CAMPAIGN, "candidate_commit": commit, "stage": "development", "model": MODEL,
                "provider": "openrouter", "upstream_provider": "groq", "max_provider_calls": MAX_CALLS, "max_paid_usd": str(PAID_CAP_USD),
                "sampling_order": list(phrases()), "trials_per_case": 1, "files_sha256": hashes(), "frozen_at": ex.utc_now()}
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "manifest.json").open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    return commit


def verify_frozen() -> None:
    manifest = json.loads((OUT / "manifest.json").read_text(encoding="utf-8"))
    allowed = json.loads((LAB / AUTHORIZATION).read_text(encoding="utf-8"))
    ex.git(ROOT, "ls-files", "--error-unmatch", "--", str(OUT / "manifest.json"))
    ex.git(ROOT, "diff", "--quiet", "HEAD", "--", str(OUT / "manifest.json"))
    expected = (AUTHORIZATION_ID, CAMPAIGN, MODEL, MAX_CALLS, PAID_CAP_USD)
    if manifest["files_sha256"] != hashes() or expected != (allowed["authorization_id"], allowed["campaign"], allowed["model"], allowed["max_attempts"],
                                                            Decimal(allowed["authorized_paid_spend_usd"])):
        raise ex.ExecutionBlocked("frozen_files_changed")


def decode(result: dict) -> dict | None:
    try:
        return validate_output("classifier", json.loads(result["content"])) if result.get("finish_reason") == "stop" else None
    except (BoundaryError, KeyError, TypeError, ValueError):
        return None


def score(answers: list[dict]) -> dict:
    """The criteria written in phase 088 before the run."""
    rows = phrases()
    new = wq.judged({a["phrase_id"]: a["output"] for a in answers}, rows)
    old = json.loads(BASELINE.read_text(encoding="utf-8"))["current"]
    criteria = {"all_phrases": len(answers) == len(rows), "finds_80_percent": new["found"] >= 26, "at_most_2_false": new["false_conflicts"] <= 2,
                "at_most_1_escalation": new["escalated"] <= 1, "at_most_5_wrong_categories": len(new["wrong_category_ids"]) <= 5}
    return {"campaign_id": CAMPAIGN, "model": MODEL, "phrases": len(answers), "larger_model": new, "baseline_20b": old,
            "found_only_by_larger": sorted(set(old["missed_ids"]) - set(new["missed_ids"])), "found_only_by_20b": sorted(set(new["missed_ids"]) - set(old["missed_ids"])),
            "criteria": criteria, "passes": all(criteria.values())}


def run(transport, ledger: CampaignLedger, out: Path, spend: Spend, sleep=time.sleep) -> dict:
    if ledger.reserved_trials() or (out / "answers.jsonl").exists():
        raise ex.ExecutionBlocked("campaign_already_started_no_replay")
    answers, totals, reason = [], [0, 0], None
    for name, row in phrases().items():
        ledger.reserve(case_id=name, trial=1, input_tokens=2048, output_tokens=256, estimated_cost_usd=ex.TRIAL_COST / 4, caps=ex.LEDGER_CAPS, calls=1)
        try:
            sent = wq.payload(row["input"], "current")
            result = transport.request({"case_id": name, "call_index": 1, "payload": sent, "timeout_seconds": 20})
            rejected = result.get("provider_error_code") == "json_validate_failed"
            if result["status"] != "ok" and not rejected:
                raise ex.ExecutionBlocked(result["reason"])
            used = spend.usage(name, result["attempt_id"] if rejected else None)
            if used["input_tokens"] > input_bound(sent) or used["output_tokens"] > 256:
                raise ex.ExecutionBlocked("accounting")
        except Exception as error:
            reason = ex.safe_reason(error)
            ledger.complete(case_id=name, trial=1, input_tokens=None, output_tokens=None, actual_cost_usd=None, outcome="stopped", error_class=reason)
            break
        answers.append({"phrase_id": name, "output": None if rejected else decode(result)})
        ex.append_jsonl(out / "answers.jsonl", answers[-1])
        totals = [totals[0] + used["input_tokens"], totals[1] + used["output_tokens"]]
        # The ledger keeps its reference price; the real cost is in the spend file. A rejected call keeps the whole reservation.
        ledger.complete(case_id=name, trial=1, input_tokens=None if rejected else used["input_tokens"], output_tokens=None if rejected else used["output_tokens"],
                        actual_cost_usd=None if rejected else ex.cost_of(used["input_tokens"], used["output_tokens"]),
                        outcome="graded" if rejected else "ok", error_class="output_schema" if rejected else None)
        sleep(1)
    report = {**score(answers), "status": "COMPLETE" if reason is None else "INCOMPLETE", "stop_reason": reason,
              "input_tokens": totals[0], "output_tokens": totals[1], "paid_usd_upper_bound": str(spend.spent())}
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
    spend = Spend(wq.SPEND, CAMPAIGN, PAID_CAP_USD, MAX_CALLS, worst_call(MAX_PRICE))
    transport = OpenRouterTransport(read_key(LAB / ".env"), spend, model=MODEL, max_price=MAX_PRICE)
    transport.preflight()
    ledger = CampaignLedger(ROOT / "artifacts/evals/live/ledger.sqlite", campaign_id=CAMPAIGN)
    # 168 calls stay kept for the one holdout.
    if ledger.totals()["requests"] + MAX_CALLS + 168 > ex.LEDGER_CAPS["requests"]:
        raise ex.ExecutionBlocked("capacity")
    with machine_lease(LAB / ".runtime/llm-live-readiness/campaign.lock"), CampaignLease(ROOT / "artifacts/evals/live/campaign.lock", campaign_id=CAMPAIGN):
        report = run(transport, ledger, OUT, spend)
    print(json.dumps(report))
    return 0 if report["status"] == "COMPLETE" else 2


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ex.ExecutionBlocked, BoundaryError, OSError, subprocess.SubprocessError) as error:
        print(json.dumps({"status": "INCOMPLETE", "reason": ex.safe_reason(error)}))
        raise SystemExit(2)
