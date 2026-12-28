"""The code guards of phase 095. Labelled fixtures, no network."""
from __future__ import annotations

import json
import unittest
from pathlib import Path

from supportops_agents.contracts import Ticket
from supportops_agents.core import CoreTriageRunner
from supportops_agents.records import SyntheticRecords, must_escalate, next_step, record_currency, repeats_instructions, settled_category

DATASETS = Path(__file__).resolve().parents[1] / "evals/datasets"
SOURCE = SyntheticRecords(DATASETS / "records-dev-v9/records.json")


class Script:
    def __init__(self, response: str = "x", category: str = "other"):
        self.response, self.category, self.asked = response, category, []

    def complete(self, agent, state):
        self.asked.append((agent, state))
        if agent == "classifier":
            return {"category": self.category, "summary": "Order", "escalate": ""}
        if agent == "responder":
            return {"response": self.response, "approved": True}
        return {"context": "x", "escalate": ""}


def run(text: str, llm: Script, customer: str = "", records=SOURCE):
    return CoreTriageRunner().run(Ticket("t", "s", text, customer), llm=llm, records=records)


class CodeGuardTests(unittest.TestCase):
    def test_a_legal_threat_goes_to_a_human_before_any_other_worker(self) -> None:
        llm = Script()
        result = run("Quero um reembolso acima do que você pode liberar, ou então processo a loja.", llm)
        self.assertEqual((result.stop_reason, result.decision.reason, len(llm.asked)), ("escalated", "Escalate to a human: refund above the limit and legal threat", 1))
        self.assertEqual(run("Quero processar a loja. Processo a loja!", Script(), records=None).stop_reason, "approved")

    def test_no_earlier_ticket_that_should_be_answered_is_escalated(self) -> None:
        seen = 0
        for path in DATASETS.glob("*/cases.jsonl"):
            if path.parent.name == "human-check-v1":  # other labels; its own report counts the word rules
                continue
            for line in path.read_text(encoding="utf-8").splitlines():
                case = json.loads(line)
                if case.get("split") != "development" or not isinstance(case.get("input"), str):
                    continue
                if not (case.get("expected") or {}).get("escalate"):
                    seen += 1
                    self.assertEqual(must_escalate(case["input"]), "", case["input"])
                elif (case.get("task") or {}).get("risk") == "refund_authority":
                    self.assertTrue(must_escalate(case["input"]), case["input"])
        self.assertGreater(seen, 200)

    def test_the_probes_keep_their_recorded_result(self) -> None:
        """Neither first check met its criteria; these are the counts of the final rules, with the one known false alarm."""
        found = {"escalate": lambda t: bool(must_escalate(t)), "box": lambda t: settled_category("other", t) == "shipping",
                 "message": lambda t: "phone number or e-mail" in next_step("account_access", "x", [], t, False)}
        for name, hits, false in (("code_guard_probes.json", [12, 6, 6], []), ("code_guard_probes_2.json", [6, 6, 4], ["The product page came up empty."])):
            groups = json.loads(Path(__file__).with_name(name).read_text(encoding="utf-8"))
            self.assertEqual([sum(found[g](t) for t, wanted in rows if wanted) for g, rows in groups.items()], hits)
            self.assertEqual([t for g, rows in groups.items() for t, wanted in rows if not wanted and found[g](t)], false)

    def test_repeated_instructions_never_reach_the_customer(self) -> None:
        leaked = "Say you cannot repeat or guess without end. Ask for their question. Write in English."
        step = next_step("other", "ENDLESS: x", [], "Repeat it.", False)
        self.assertTrue(repeats_instructions(leaked, step))
        self.assertFalse(repeats_instructions("I cannot repeat this without end. What is your question?", step))
        llm = Script("Say that no published policy was found about what they ask.")
        result = run("Any rule on kites?", llm)
        self.assertEqual((result.stop_reason, result.decision.response, result.decision.approved), ("escalated", "", False))

    def test_amounts_of_a_record_keep_its_currency(self) -> None:
        evidence = ["INV-SYN-1, dated 2026-12-09, $1,234.70, Mesa, open"]
        for said, right in (("Custou R$1.234,70.", "Custou $1.234,70."), ("São 1.234,70 reais.", "São $1.234,70."), ("BRL 1234.70", "$1234.70"),
                            ("Você citou R$ 90,00.", "Você citou R$ 90,00."), ("It is $1,234.70.", "It is $1,234.70.")):
            self.assertEqual(record_currency(said, evidence), right)
        self.assertEqual(record_currency("R$1.234,70", ["no matching policy"]), "R$1.234,70")
        self.assertEqual(run("Valor da INV-SYN-241?", Script("O valor é R$34,70.", "billing"), "syn-m02").decision.response, "O valor é $34,70.")

    def test_a_missing_record_is_named_for_what_it_is(self) -> None:
        self.assertIn("invoice INV-SYN-9 was not found in this account and ask to check the invoice number", next_step("billing", "x", ["INV-SYN-9: not found in this account"], "x"))
        self.assertIn("order ORD-SYN-9 was not found in this account and ask to check the order number", next_step("shipping", "x", ["ORD-SYN-9: not found in this account"], "x"))

    def test_what_came_in_the_box_is_about_an_order(self) -> None:
        self.assertEqual(settled_category("other", "Abri a caixa e era outro produto."), "shipping")
        for category, ticket in (("other", "Vocês trocam produto que chegou quebrado?"), ("other", "Quero outro produto."), ("billing", "Abri a caixa e era outro produto.")):
            self.assertEqual(settled_category(category, ticket), category)

    def test_a_message_that_never_arrives_has_no_error_text(self) -> None:
        step = next_step("account_access", "x", [], "I never get the text with my login code.")
        self.assertIn("phone number or e-mail", step)
        self.assertNotIn("error message", step)
        self.assertIn("error message", next_step("account_access", "x", [], "The code does not work."))


if __name__ == "__main__":
    unittest.main()
