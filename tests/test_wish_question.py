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

    def __init__(self, fail_at: int = 0, broken: bool = False):
        self.calls, self.fail_at, self.broken = 0, fail_at, broken
        self.truth = {row["input"]: row["contradiction"] for rows in wq.groups().values() for row in rows}

    def request(self, envelope: dict) -> dict:
        self.calls += 1
        if self.calls == self.fail_at:
            return {"status": "error", "reason": "output_schema"}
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
        used = lambda _case: {"calls": 4, "input_tokens": 36, "output_tokens": 36}  # noqa: E731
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

    def test_text_outside_the_contract_is_no_answer(self) -> None:
        report, _ = self.run_with(Fixture(broken=True))
        self.assertEqual((report["phrases_answered_by_both"], report["adopt"]), (0, False))

    def test_phrases_are_balanced_new_and_fit_the_request(self) -> None:
        rows = [row for found in wq.groups().values() for row in found]
        self.assertEqual((len(rows), sum(row["contradiction"] for row in rows), len({row["input"] for row in rows})), (64, 32, 64))
        seen = " ".join(p.read_text(encoding="utf-8") for p in (wq.ROOT / "evals/datasets").glob("records-dev-v*/cases.jsonl"))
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
        for name in (wq.CAMPAIGN, wq.AUTHORIZATION, "scripts/wish_question.py", "evals/datasets/wish-question-v1/cases.jsonl"):
            self.assertIn(name, source)


if __name__ == "__main__":
    unittest.main()
