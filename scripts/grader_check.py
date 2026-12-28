"""Measure the task grader against known labels. No provider access; prints and saves case IDs, counts and fixed labels only.

`calibration NAME`: a versioned file of answers written for this purpose (`evals/graders/task-grader-v1/`).
`owner`: the owner's marks on `p01-diag-v1`, read from the local git-ignored files. That run had no records.
`owner-records`: the same for `p01-records-dev-v1`, regraded with the current rules and the records that run read.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts import task_grader as tg  # noqa: E402
from scripts.diagnostic_review import read_marks, rows  # noqa: E402
from supportops_agents.records import SyntheticRecords  # noqa: E402

DATASET = ROOT / "evals/datasets/records-dev-v1"
SETS = ROOT / "evals/graders/task-grader-v1"
DIAG = ROOT / "artifacts/evals/live/p01-diag-v1"
RECORDS_RUN = ROOT / "artifacts/evals/live/p01-records-dev-v1"


def written_answer(case: dict[str, Any], text: str, source: SyntheticRecords) -> dict[str, Any]:
    """The answer of a run that took every right decision and ended with this text."""
    expected = case["expected"]
    escalated = expected["escalate"]
    query = (case["input"], expected["category"], case["customer_id"])
    evidence = () if escalated else (source.search_knowledge(*query), source.lookup_billing(*query))
    return {"category": expected["category"], "action": expected["action"], "stop_reason": "escalated" if escalated else "approved",
            "steps": tg.WORKERS[:1] if escalated else tg.WORKERS, "response": "" if escalated else text,
            "reason": text if escalated else "", "evidence": evidence}


def summary(items: list[tuple[str, bool, list[str]]]) -> dict[str, Any]:
    """`items`: (name, is good, failed labels)."""
    return {
        "answers": len(items), "good": sum(good for _, good, _ in items), "passed": sum(not failed for _, _, failed in items),
        "agree": sum(good == (not failed) for _, good, failed in items),
        "rejected_good": {name: failed for name, good, failed in items if good and failed},
        "accepted_bad": [name for name, good, failed in items if not good and not failed],
    }


def calibration(name: str) -> dict[str, Any]:
    folders = ([ROOT / "evals/datasets" / f"records-dev-v{number}" for number in (7, 8)] if name.startswith("choose-")
               else [ROOT / "evals/datasets" / name.removeprefix("oracle-") if name.startswith("oracle-") else DATASET])
    by_id = {}
    for folder in folders:
        cases, records = tg.load(folder)
        by_id |= {c["case_id"]: (c, records, SyntheticRecords(folder / "records.json")) for c in cases}
    items = []
    for row in rows(SETS / f"{name}.jsonl"):
        case, records, source = by_id[row["case_id"]]
        items.append((f"{row['case_id']} ({row['why']})", bool(row["good"]), tg.grade(case, written_answer(case, row["text"], source), records)))
    return {"grader": tg.GRADER, "set": name, **summary(items)}


def doubtful(sheet: str) -> set[str]:
    blocks = re.split(r"^## (?=p01-(?:live|rec)-\d+$)", sheet, flags=re.MULTILINE)[1:]
    return {block.splitlines()[0].strip() for block in blocks if re.search(r"^Motivo:\s*\(dúvida\)", block, flags=re.MULTILINE)}


def owner(run: Path) -> dict[str, Any]:
    sheet = (run / "review.md").read_text(encoding="utf-8")
    marks, unsure = read_marks(sheet), doubtful(sheet)
    answers, trials = {a["case_id"]: a for a in rows(run / "answers.jsonl")}, {t["case_id"]: t for t in rows(run / "trials.jsonl")}
    loaded, source = tg.load(DATASET)
    with_records = run.name == RECORDS_RUN.name
    cases = {c["case_id"]: c for c in loaded} if with_records else {c["source_case_id"]: c for c in loaded if c["source_case_id"]}
    if not set(marks) == set(answers) == set(trials) == set(cases):
        raise ValueError("marks, answers, trials and cases differ")
    items = []
    for name in sorted(marks):
        saved = answers[name]
        answer = None if saved["failure"] else {
            **{key: saved[key] for key in ("category", "action", "response", "reason")}, "evidence": saved.get("evidence", ()),
            "stop_reason": trials[name]["observation"]["stop_reason"], "steps": [step["agent"] for step in saved["steps"]]}
        items.append((name, marks[name], tg.grade(cases[name], answer, source if with_records else None)))
    return {
        "grader": tg.GRADER, "set": f"owner marks on {run.name}",
        "note": "regraded after the marks were known" if with_records else "already seen by the author; not evidence for new cases",
        "all": summary(items), "certain_marks": summary([i for i in items if i[0] not in unsure]),
        "doubtful_marks": summary([i for i in items if i[0] in unsure]), "labels": {name: failed for name, _, failed in items},
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", help="owner, or a set name such as calibration-a")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    result = json.dumps(owner({"owner": DIAG, "owner-records": RECORDS_RUN}[args.target]) if args.target.startswith("owner") else calibration(args.target), indent=2)
    if args.output:
        with args.output.open("x", encoding="utf-8", newline="\n") as stream:  # a first result is never replaced
            stream.write(result + "\n")
    print(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
