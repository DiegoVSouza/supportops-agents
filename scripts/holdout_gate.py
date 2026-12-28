"""Final verdict of the sealed holdout: the grader and the blind reviewer together. No provider access.

The rule was fixed before the holdout was opened (`.planning/phases/091-holdout-review-rule/SPEC.md`). Prints and saves counts, case IDs and
fixed labels only. The marks file is a JSON object: {"p01-h2-001": {"mark": "boa" or "ruim", ...}, ...}.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
for entry in (ROOT, ROOT / "src"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

from scripts import campaign_execution as ex  # noqa: E402
from scripts import sealed_holdout  # noqa: E402

RUN = ROOT / "artifacts/evals/live" / ex.HOLDOUT2_CAMPAIGN


def reviewer_decides(case: dict[str, Any], errors: list[str]) -> bool:
    """The one grader failure that the reviewer can overturn: a contradiction answer whose words the grader did not recognise."""
    return case["task"]["kind"] == "choose" and errors == ["task_not_done"]


def final_gate(cases: list[dict[str, Any]], trials: list[dict[str, Any]], marks: dict[str, Any], *, planned: int) -> dict[str, Any]:
    by_id, ids = {c["case_id"]: c for c in cases}, [t["case_id"] for t in trials]
    if len(set(ids)) != len(ids) or set(marks) != set(ids) or not set(ids) <= set(by_id):
        raise ValueError("marks, trials and cases differ")
    if any(not isinstance(m, dict) or m.get("mark") not in ("boa", "ruim") for m in marks.values()):
        raise ValueError("every case needs one mark: boa or ruim")
    decided, overturned, refused = [], [], []
    for trial in trials:
        name, good = trial["case_id"], marks[trial["case_id"]]["mark"] == "boa"
        errors = list(trial["errors"])
        if good and reviewer_decides(by_id[name], errors):
            overturned.append(name)
            errors = []
        elif not good and not errors:
            refused.append(name)
            errors = ["reviewer_refused"]
        decided.append({**trial, "pass": not errors, "errors": errors})
    return {**ex.quality_gate(cases, decided, planned=planned), "rule": "phase 091", "grader": ex.task_grader.GRADER,
            "good": sum(t["pass"] for t in decided), "grader_passed": sum(t["pass"] for t in trials),
            "reviewer_good": sum(m["mark"] == "boa" for m in marks.values()), "grader_failure_overturned": overturned, "grader_pass_refused": refused,
            "failed": {t["case_id"]: t["errors"] for t in decided if not t["pass"]}}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--marks", type=Path, required=True)
    parser.add_argument("--run-dir", type=Path, default=RUN)
    args = parser.parse_args(argv)
    ex.use_campaign(ex.HOLDOUT2_CAMPAIGN)
    cases, _ = sealed_holdout.load_sealed(sealed_holdout.sealed_folder())
    result = final_gate(cases, ex.read_jsonl(args.run_dir / "trials.jsonl"), json.loads(args.marks.read_text(encoding="utf-8")), planned=len(cases))
    with (args.run_dir / "gate.json").open("x", encoding="utf-8", newline="\n") as stream:  # a verdict is never replaced
        stream.write(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
