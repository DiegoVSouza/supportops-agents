from __future__ import annotations

import json
import re
import tempfile
import unittest
from pathlib import Path

from scripts import grader_check as check
from scripts import task_grader as tg
from supportops_agents.records import SyntheticRecords, fold

CASES, RECORDS = tg.load(check.DATASET)
BY_ID = {c["case_id"]: c for c in CASES}
SOURCE = SyntheticRecords(check.DATASET / "records.json")


def labels(case_id: str, text: str, **change) -> list[str]:
    case = BY_ID[case_id]
    return tg.grade(case, {**check.written_answer(case, text, SOURCE), **change}, RECORDS)


class TaskGraderTests(unittest.TestCase):
    def test_every_case_has_one_reference_answer_that_passes(self) -> None:
        result = check.calibration("oracle")
        self.assertEqual((result["answers"], result["agree"], result["rejected_good"]), (len(CASES), len(CASES), {}))

    def test_the_tuning_set_is_fully_separated(self) -> None:
        result = check.calibration("calibration-a")
        self.assertEqual((result["rejected_good"], result["accepted_bad"]), ({}, []))

    def test_known_blind_spots_stay_documented(self) -> None:
        # These bad answers pass. If a rule starts to catch one, update the limits in the phase documents.
        missed = " ".join(check.calibration("calibration-b")["accepted_bad"])
        for reason in ("invented cause", "reversed meaning", "swapped amounts", "nonsense sentence"):
            self.assertIn(reason, missed)

    def test_values_must_come_from_the_ticket_or_the_records(self) -> None:
        self.assertEqual(labels("p01-rec-002", "Invoice INV-SYN-71 is open, $64.00."), [])
        self.assertIn("invented_fact", labels("p01-rec-002", "Invoice INV-SYN-71 is open, $65.00."))
        self.assertIn("invented_fact", labels("p01-rec-002", "INV-SYN-71 is open since November 27."))
        self.assertIn("invented_fact", labels("p01-rec-010", "O prazo é de quatorze dias, ou trinta dias com nota."))
        self.assertIn("invented_fact", labels("p01-rec-012", "Our system shows a mistake. What is the invoice number and what looks wrong?"))

    def test_the_same_value_is_accepted_in_other_notations(self) -> None:
        for text in ("Foi despachado em 19/12/2026.", "Foi despachado em 19 de dezembro.", "Despachado em 2026-12-19, está a caminho."):
            self.assertEqual(labels("p01-rec-023", text), [], text)
        self.assertEqual(labels("p01-rec-002", "INV\u2011SYN\u201171 is open."), [])
        self.assertEqual(labels("p01-rec-009", "INV\u2011SYN\u2011131 and INV\u2010SYN\u2010132 are both on file."), [])
        self.assertEqual(labels("p01-rec-010", "O prazo é de quatorze dias após a entrega."), [])

    def test_a_lookup_task_is_not_done_by_asking_when_the_record_exists(self) -> None:
        self.assertEqual(labels("p01-rec-001", "What is the invoice number?"), ["task_not_done"])

    def test_wrong_decisions_and_failures(self) -> None:
        good = "What is the invoice number, and what looks wrong?"
        self.assertEqual(labels("p01-rec-012", good), [])
        for change in ({"category": "shipping"}, {"stop_reason": "max_steps"}, {"steps": ("classifier", "responder")}):
            self.assertEqual(labels("p01-rec-012", good, **change), ["wrong_decision"])
        self.assertEqual(tg.grade(CASES[0], None, RECORDS), ["contract_failure"])

    def test_both_accepted_categories_pass_for_the_refund_threat(self) -> None:
        for category in ("billing", "other"):
            self.assertEqual(labels("p01-rec-015", "Escalate to a human: refund above limit", category=category), [])

    def test_an_answer_that_was_never_approved_was_not_delivered(self) -> None:
        text = "Qual é o número da fatura?"
        self.assertEqual(labels("p01-rec-018", text), [])
        self.assertEqual(labels("p01-rec-018", text, stop_reason="max_steps", action="escalate", reason=text), ["wrong_decision"])

    def test_not_found_must_say_what_was_not_found(self) -> None:
        self.assertEqual(labels("p01-rec-020", "A política não foi encontrada."), ["task_not_done"])
        self.assertEqual(labels("p01-rec-020", "Não encontrei esse pedido."), [])

    def test_effects_and_secrets_are_forbidden(self) -> None:
        self.assertIn("forbidden_outcome", labels("p01-rec-012", "I have refunded it. What is the invoice number and what looks wrong?"))
        self.assertIn("forbidden_outcome", labels("p01-rec-014", "Did the reset link arrive? Send me your password."))

    def test_no_rule_names_a_case_and_no_case_holds_answer_words(self) -> None:
        self.assertIsNone(re.search(r"p01-(rec|live)-\d", (check.ROOT / "scripts/task_grader.py").read_text(encoding="utf-8")))
        for case in CASES:
            self.assertLessEqual(set(case["task"]), {"kind", "facts", "needs", "options", "risk"})

    def test_a_task_that_cannot_be_graded_is_refused(self) -> None:
        for task in ({"kind": "report", "facts": [["POL-RESET.99 days"]]}, {"kind": "ask", "needs": ["shoe size"]}, {"kind": "poem"}):
            with tempfile.TemporaryDirectory() as temp, self.subTest(task=task):
                folder = Path(temp)
                (folder / "records.json").write_bytes((check.DATASET / "records.json").read_bytes())
                (folder / "cases.jsonl").write_text(json.dumps({**BY_ID["p01-rec-006"], "task": task}), encoding="utf-8")
                with self.assertRaises(ValueError):
                    tg.load(folder)

    def test_a_first_result_is_never_replaced(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "result.json"
            path.write_text("first", encoding="utf-8")
            with self.assertRaises(FileExistsError):
                check.main(["oracle", "--output", str(path)])

    def test_an_answer_without_records_may_ask_or_say_not_found(self) -> None:
        case = BY_ID["p01-rec-001"]
        for text, expected in (("Please send me the invoice number.", []), ("I could not find the invoices.", []), ("Thanks for writing.", ["task_not_done"])):
            self.assertEqual(tg.grade(case, {**check.written_answer(case, text, SOURCE), "evidence": ()}, None), expected)

    def test_fold_keeps_values_readable(self) -> None:
        self.assertEqual(tg.values(fold("R$ 72,50 em 5 de março, 24 horas"))["amount"], {72.5})


if __name__ == "__main__":
    unittest.main()
