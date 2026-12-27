from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from scripts import campaign_execution as ex
from scripts import wish_question as wq
from scripts.campaign_ledger import CampaignLedger
from supportops_agents.accounted_live import MODEL, input_bound


class Fixture:
    """Answers like a model that lists wishes well and flags nothing; labelled fixture, no network."""

    provenance = "fixture"

    def __init__(self, fail_at: int = 0, broken: bool = False, reject_at: int = 0):
        self.calls, self.fail_at, self.broken, self.reject_at = 0, fail_at, broken, reject_at
        self.truth = {row["input"]: row["contradiction"] for rows in wq.groups().values() for row in rows}

    def request(self, envelope: dict) -> dict:
        self.calls += 1
        if self.calls == self.fail_at:
            return {"status": "error", "reason": "output_schema"}
        if self.calls == self.reject_at:
            return {"status": "INCOMPLETE", "reason": "output_schema", "http_status": 400, "provider_error_code": "json_validate_failed", "attempt_id": "a" * 32}
        body = json.loads(envelope["payload"]["messages"][1]["content"])["input"]
        listed = "WANTS:" in body["next_step"] and self.truth[body["ticket"]["description"]]
        summary = "WANTS: cancel, deliver. Order" if listed else "Order"
        content = "{" if self.broken else json.dumps({"category": "shipping", "summary": summary, "escalate": ""})
        return {"status": "ok", "model": MODEL, "usage": {"input_tokens": 9, "output_tokens": 9}, "finish_reason": "stop", "content": content}

    def close(self) -> None:
        pass


class WishQuestionTests(unittest.TestCase):
    def run_with(self, transport: Fixture) -> tuple[dict, CampaignLedger]:
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        ledger = CampaignLedger(folder / "ledger.sqlite", campaign_id=wq.CAMPAIGN)
        seen = [0]

        def used(_case: str, rejected: str | None = None) -> dict:
            before, seen[0] = seen[0], transport.calls
            return {"calls": transport.calls - before, "input_tokens": 36, "output_tokens": 36}

        report = wq.run(lambda _case: transport, ledger, folder, used, sleep=lambda _s: None)
        with self.assertRaisesRegex(ex.ExecutionBlocked, "no_replay"):
            wq.run(lambda _case: transport, ledger, folder, used, sleep=lambda _s: None)
        return report, ledger

    def test_the_whole_run_asks_128_times_and_applies_the_criteria(self) -> None:
        transport = Fixture()
        report, ledger = self.run_with(transport)
        self.assertEqual((transport.calls, report["status"], report["phrases_answered_by_both"], ledger.totals()["requests"]), (128, "COMPLETE", 64, 128))
        self.assertEqual((report["wishes"]["found"], report["adopt"]), (32, True))
        self.assertEqual(report["wishes"]["false_conflicts"], report["code_alone"]["false_conflicts"])
        self.assertEqual(report["current"]["found"], report["code_alone"]["found"])

    def test_a_provider_failure_stops_and_adopts_nothing(self) -> None:
        transport = Fixture(fail_at=6)
        report, _ = self.run_with(transport)
        self.assertEqual((transport.calls, report["status"], report["stop_reason"], report["adopt"]), (6, "INCOMPLETE", "output_schema", False))

    def test_text_outside_the_contract_is_an_error_of_the_question(self) -> None:
        report, _ = self.run_with(Fixture(broken=True))
        for question in wq.QUESTIONS:
            self.assertEqual((report[question]["found"], report[question]["false_conflicts"], len(report[question]["wrong_category_ids"])), (0, 32, 64))
        self.assertFalse(report["adopt"])

    def test_a_rejected_json_is_an_error_and_the_run_goes_on(self) -> None:
        transport = Fixture(reject_at=6)  # second trial, second call: the new question of its first phrase
        report, ledger = self.run_with(transport)
        self.assertEqual((transport.calls, report["status"], report["phrases_answered_by_both"]), (126, "COMPLETE", 63))
        self.assertEqual(report["wishes"]["invalid_output_ids"], [wq.groups()["p01-wr-02"][0]["phrase_id"]])
        self.assertEqual(sum(row["error_class"] == "output_schema" for row in ledger.reserved_trials()), 1)

    def test_phrases_are_balanced_new_and_fit_the_request(self) -> None:
        rows = [row for found in wq.groups().values() for row in found]
        self.assertEqual((len(rows), sum(row["contradiction"] for row in rows), len({row["input"] for row in rows})), (64, 32, 64))
        seen = " ".join(p.read_text(encoding="utf-8") for p in (wq.ROOT / "evals/datasets").glob("*-v[1-9]/cases.jsonl")
                        if p.parent.name.startswith("records-dev") or p.parent.name == "wish-question-v1")
        seen += (wq.ROOT / "tests/contradiction_probes.json").read_text(encoding="utf-8")
        for row in rows:
            self.assertNotIn(row["input"], seen)
            for question in wq.QUESTIONS:
                self.assertLessEqual(input_bound(wq.payload(row["input"], question)), 2048)

    def test_the_allocation_matches_and_the_boundary_freezes_the_same_files(self) -> None:
        owner = json.loads((wq.ROOT / "evals/live-execution.json").read_text(encoding="utf-8"))
        self.assertEqual(owner["allocations"][wq.CAMPAIGN], {"stage": "development", "case_ids": list(wq.groups()), "trials_per_case": 1, "max_trials": 32})
        self.assertIn(wq.AUTHORIZATION, wq.guard_files())
        source = (wq.ROOT / "src/supportops_agents/accounted_live.py").read_text(encoding="utf-8")
        for name in (wq.CAMPAIGN, wq.AUTHORIZATION, "scripts/wish_question.py", "evals/datasets/wish-question-v2/cases.jsonl"):
            self.assertIn(name, source)


if __name__ == "__main__":
    unittest.main()
