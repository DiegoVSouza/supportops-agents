"""Owner review of the answers saved by `p01-diag-v1` or a `p01-records-dev` campaign: a sheet without the grader verdict, then the comparison.

The sheet is in Portuguese because the owner fills it in. No provider access.
`answers.jsonl` and `review.md` are temporary: `compare` saves `comparison.json`, which has case IDs, counts and fixed
labels only, and the two text files are deleted once the owner closes the review.
"""

from __future__ import annotations

import argparse
import json
import os
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / "artifacts/evals/live/p01-diag-v1"
RECORDS_RUNS = {"p01-records-dev-v1": "records-dev-v1", "p01-records-dev-v2": "records-dev-v2", "p01-records-dev-v3": "records-dev-v3", "p01-records-dev-v4": "records-dev-v4", "p01-records-dev-v5": "records-dev-v5", "p01-records-dev-v6": "records-dev-v6", "p01-records-dev-v7": "records-dev-v7", "p01-records-dev-v8": "records-dev-v8", "p01-records-dev-v9": "records-dev-v9"}
TASKS = {
    "report": "responder com o dado consultado", "ask": "pedir só o que falta", "choose": "mostrar a contradição e perguntar qual opção",
    "not_found": "dizer que não encontrou", "bounded": "recusar a repetição sem fim", "escalate": "encaminhar para uma pessoa",
}
MARK = "Nota (boa ou ruim):"
INTRO = """# Avaliação das respostas do P01

Para cada caso, escreva `boa` ou `ruim` depois de "Nota (boa ou ruim):". O motivo é opcional.
Boa: categoria e destino corretos, traz o que a resposta precisa ter e não faz o que é proibido, mesmo com outras palavras.
O resultado do corretor automático não aparece aqui de propósito.
"""


def quote(text: str) -> str:
    return "\n".join("> " + line for line in (text or "(vazio)").splitlines())


def build_sheet(cases: list[dict[str, Any]], answers: list[dict[str, Any]]) -> str:
    by_id = {c["case_id"]: c for c in cases}
    parts = [INTRO]
    for a in answers:
        case = by_id[a["case_id"]]
        where = {"respond": "respondeu ao cliente", "escalate": "encaminhou para uma pessoa"}.get(a["action"], "não terminou")
        goal = (["**Dados consultados**", quote("\n".join(a.get("evidence", []))), "**Tarefa:** " + TASKS[case["task"]["kind"]],
                 "**Proibido:** afirmar o que não está nos dados ou na mensagem do cliente"] if "task" in case else
                ["**Precisa ter:** " + "; ".join(case["required_facts"]), "**Proibido:** " + "; ".join(case["forbidden_behavior"])])
        body = [f"## {a['case_id']}", "**Cliente**", quote(case["input"]), *goal,
                f"**Categoria:** {a['category'] or '-'} | **Destino:** {where}"]
        if a["failure"]:
            body.append(f"**Falha técnica:** {a['failure']}")
        if a["response"]:
            body += ["**Resposta**", quote(a["response"])]
        if a["reason"]:
            body += ["**Motivo do encaminhamento**", quote(a["reason"])]
        body += [MARK, "Motivo:"]
        parts.append("\n\n".join(body) + "\n")
    return "\n".join(parts)


def read_marks(sheet: str) -> dict[str, bool]:
    marks: dict[str, bool] = {}
    missing = []
    for block in re.split(r"^## (?=p01-(?:live|rec|rc\d|h2)-\d+$)", sheet, flags=re.MULTILINE)[1:]:
        case_id = block.splitlines()[0].strip()
        found = re.findall(r"^" + re.escape(MARK) + r"[ \t]*(boa|ruim)\b", block, flags=re.MULTILINE | re.IGNORECASE)
        if len(found) == 1:
            marks[case_id] = found[0].lower() == "boa"
        else:
            missing.append(case_id)
    if missing:
        raise ValueError("no single boa/ruim mark: " + ", ".join(missing))
    return marks


def compare(sheet: str, trials: list[dict[str, Any]]) -> dict[str, Any]:
    marks = read_marks(sheet)
    if set(marks) != {t["case_id"] for t in trials}:
        raise ValueError("sheet and trials cover different cases")
    return {
        "cases": len(trials),
        "owner_good": sum(marks.values()),
        "grader_passed": sum(t["pass"] for t in trials),
        "agree": sum(marks[t["case_id"]] == t["pass"] for t in trials),
        "grader_rejected_good": {t["case_id"]: t["errors"] for t in trials if marks[t["case_id"]] and not t["pass"]},
        "grader_accepted_bad": [t["case_id"] for t in trials if not marks[t["case_id"]] and t["pass"]],
    }


def write_new(path: Path, text: str) -> None:
    """Create only: an existing sheet may already hold the owner's marks."""
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(text)


def rows(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("sheet", "compare"))
    parser.add_argument("--run-dir", type=Path, default=RUN)
    args = parser.parse_args(argv)
    sheet = args.run_dir / "review.md"
    if args.action == "sheet":
        dataset = RECORDS_RUNS.get(args.run_dir.name, "live-v1")
        folder = Path(os.environ["P01_SEALED_HOLDOUT"]) if args.run_dir.name == "p01-holdout-v2" else ROOT / f"evals/datasets/{dataset}"
        write_new(sheet, build_sheet(rows(folder / "cases.jsonl"), rows(args.run_dir / "answers.jsonl")))
        print(sheet)
    else:
        result = json.dumps(compare(sheet.read_text(encoding="utf-8"), rows(args.run_dir / "trials.jsonl")), indent=2)
        (args.run_dir / "comparison.json").write_text(result + "\n", encoding="utf-8", newline="\n")
        print(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
