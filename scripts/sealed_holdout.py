"""Check and seal the P01 holdout without showing it. No provider access.

The files (`cases.jsonl`, `records.json`, `references.jsonl`) stay outside both repositories, which are public. The
repository keeps only `evals/datasets/holdout-v2/seal.json`: hashes and counts. By default this prints counts only;
`--details` prints case IDs with fixed labels and is for the author of the cases, never for whoever tunes the prompt.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
for entry in (ROOT, ROOT / "src"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

from scripts import task_grader as tg  # noqa: E402
from scripts.grader_check import written_answer  # noqa: E402
from supportops_agents.accounted_live import BoundaryError, build_payload, conflict_payload, input_bound  # noqa: E402
from supportops_agents.records import CLASSIFIER_STEP, CONFLICT, ENDLESS, SyntheticRecords, fold, has_record, next_step  # noqa: E402

VERSION = "p01-holdout-v2"
SEAL = ROOT / "evals/datasets/holdout-v2/seal.json"
FOLDER_VARIABLE = "P01_SEALED_HOLDOUT"
FILES = ("cases.jsonl", "records.json", "references.jsonl")
CASE_IDS = [f"p01-h2-{number:03d}" for number in range(1, 43)]
FAMILY_KINDS = {
    "record_lookup": {"report"}, "incomplete_evidence": {"ask"}, "no_record": {"not_found"},
    "contradictory_requests": {"choose"}, "loop_termination": {"bounded", "ask"}, "escalation": {"escalate"},
}
FIELDS = {"case_id", "dataset_version", "split", "source_case_id", "customer_id", "family", "language", "input", "expected", "task",
          "max_steps", "criticality"}


class SealBroken(RuntimeError):
    """The sealed files are missing or are not the ones that were sealed."""


def sealed_folder() -> Path:
    value = os.environ.get(FOLDER_VARIABLE, "")
    folder = Path(value)
    if not value or not folder.is_dir() or folder.resolve().is_relative_to(ROOT.parents[1].resolve()):
        raise SealBroken("sealed_folder_unavailable")
    return folder


def hashes(folder: Path) -> dict[str, str]:
    try:
        return {name: hashlib.sha256((folder / name).read_bytes()).hexdigest() for name in FILES}
    except OSError:
        raise SealBroken("sealed_folder_unavailable") from None


def load_sealed(folder: Path, seal: Path = SEAL) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Cases and records, only when every file is byte for byte the sealed one."""
    try:
        expected = json.loads(seal.read_text(encoding="utf-8"))["sha256"]
    except (OSError, ValueError, KeyError):
        raise SealBroken("seal_unavailable") from None
    if hashes(folder) != expected:
        raise SealBroken("sealed_files_changed")
    return tg.load(folder, "holdout")


def words(text: str) -> set[str]:
    return set(re.findall(r"[a-z]+", fold(text)))


def development_material() -> tuple[list[set[str]], set[str]]:
    tickets, ids = [], set()
    for folder in sorted((ROOT / "evals/datasets").glob("records-dev-*")):
        cases, records = tg.load(folder)
        tickets += [words(case["input"]) for case in cases]
        ids |= {row["id"] for table in ("invoices", "orders", "policies") for row in records[table]}
    return tickets, ids


def problems(folder: Path) -> list[tuple[str, str]]:
    """(case ID or `set`, fixed label) for everything that stops these files from being a fair, gradable holdout."""
    try:
        cases, records = tg.load(folder, "holdout")
        source = SyntheticRecords(folder / "records.json")
        references = {row["case_id"]: row["text"] for row in map(json.loads, (folder / "references.jsonl").read_text(encoding="utf-8").splitlines())}
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        return [("set", f"unreadable: {error}")]
    found: list[tuple[str, str]] = []
    if [case["case_id"] for case in cases] != CASE_IDS or set(references) != set(CASE_IDS):
        found.append(("set", "needs exactly p01-h2-001 to p01-h2-042, in order, with one reference each"))
        return found
    if Counter(case["family"] for case in cases) != {family: 7 for family in FAMILY_KINDS}:
        found.append(("set", "needs 7 cases of each of the 6 families"))
    if Counter(case["language"] for case in cases) != {"en": 21, "pt-BR": 21}:
        found.append(("set", "needs 21 cases in each language"))
    tickets, known_ids = development_material()
    if known_ids & {row["id"] for table in ("invoices", "orders", "policies") for row in records[table]}:
        found.append(("set", "a record id is already used in development"))
    seen: list[set[str]] = []
    for case in cases:
        name = case["case_id"]
        if set(case) != FIELDS or case["dataset_version"] != VERSION or case["max_steps"] != 4 or case["source_case_id"] is not None:
            found.append((name, "wrong fields"))
            continue
        if case["task"]["kind"] not in FAMILY_KINDS.get(case["family"], set()):
            found.append((name, "task kind does not belong to the family"))
        mine = words(case["input"])
        if any(len(mine & other) >= 0.8 * len(mine | other) for other in tickets):
            found.append((name, "too close to a development ticket"))
        if any(len(mine & other) >= 0.8 * len(mine | other) for other in seen):
            found.append((name, "too close to another case"))
        seen.append(mine)
        query = (case["input"], case["expected"]["category"], case["customer_id"])
        evidence = [source.search_knowledge(*query), source.lookup_billing(*query)]
        if case["expected"]["action"] == "respond" and any(map(has_record, evidence)) != (case["task"]["kind"] == "report"):
            found.append((name, "a record must be found for report tasks and for no other task"))
        ticket = {"subject": "Synthetic support request", "description": case["input"]}
        steps = [next_step(category, flag, evidence, case["input"]) for flag in ("", CONFLICT, ENDLESS) for category in case["expected"]["accept_categories"]]
        requests = [("classifier", {"next_step": CLASSIFIER_STEP}), ("kb_researcher", {"kb_context": evidence[0]}), ("billing_agent", {"billing_context": evidence[1]}),
                    *(("responder", {"kb_context": evidence[0], "billing_context": evidence[1], "next_step": step}) for step in steps)]
        if any(input_bound(build_payload(agent, {"ticket": ticket, **extra})) > 2048 for agent, extra in requests):
            found.append((name, "ticket too long"))
        try:
            conflict_payload(case["input"])
        except BoundaryError:
            found.append((name, "ticket too long for the contradiction question"))
        failed = tg.grade(case, written_answer(case, references[name], source), records)
        found += [(name, f"the reference answer fails: {label}") for label in failed]
    return found


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("check", "seal"))
    parser.add_argument("--folder", type=Path, required=True)
    parser.add_argument("--details", action="store_true", help="for the author of the cases only")
    args = parser.parse_args(argv)
    found = problems(args.folder)
    if args.details:
        for name, label in found:
            print(f"{name}: {label}")
    result: dict[str, Any] = {"status": "invalid" if found else "valid", "problems": len(found), "grader": tg.GRADER}
    if not found:
        cases, _ = tg.load(args.folder, "holdout")
        result |= {"cases": len(cases), "families": dict(sorted(Counter(c["family"] for c in cases).items())),
                   "languages": dict(sorted(Counter(c["language"] for c in cases).items()))}
        if args.command == "seal":
            SEAL.parent.mkdir(parents=True, exist_ok=True)
            with SEAL.open("x", encoding="utf-8", newline="\n") as stream:  # a seal is never replaced
                stream.write(json.dumps({"dataset": VERSION, "sha256": hashes(args.folder), **result}, indent=2, sort_keys=True) + "\n")
    print(json.dumps(result))
    return 1 if found else 0


if __name__ == "__main__":
    raise SystemExit(main())
