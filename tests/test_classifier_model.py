from __future__ import annotations

import io
import json
import tempfile
import unittest
from pathlib import Path

from scripts import campaign_execution as ex
from scripts import classifier_model as cm
from scripts import wish_question as wq
from scripts.campaign_ledger import CampaignLedger
from scripts.openrouter_transport import OpenRouterTransport, Spend, worst_call


class ClassifierModelTests(unittest.TestCase):
    """Labelled fixtures, no network."""

    def run_with(self, reject_at: int = 0, fail_at: int = 0) -> tuple[dict, CampaignLedger, list[dict]]:
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        truth, sent = {row["input"]: row for row in cm.phrases().values()}, []

        def send(request, timeout):
            sent.append(json.loads(request.data))
            if len(sent) == reject_at:
                return io.BytesIO(json.dumps({"error": {"code": 400, "metadata": {"provider_code": "json_validate_failed"}}}).encode())
            if len(sent) == fail_at:
                return io.BytesIO(b'{"error":{"code":429}}')
            row = truth[json.loads(sent[-1]["messages"][1]["content"])["input"]["ticket"]["description"]]
            summary = "WANTS: cancel, deliver. Order" if row["contradiction"] else "Order"
            content = json.dumps({"category": row["categories"][0], "summary": summary, "escalate": ""})
            return io.BytesIO(json.dumps({"model": cm.MODEL, "provider": "Groq", "usage": {"prompt_tokens": 9, "completion_tokens": 9, "cost": 0.0001},
                                          "choices": [{"finish_reason": "stop", "message": {"content": content}}]}).encode())

        spend = Spend(folder / "spend.jsonl", cm.CAMPAIGN, cm.PAID_CAP_USD, cm.MAX_CALLS, worst_call(cm.MAX_PRICE))
        transport = OpenRouterTransport("test-key", spend, model=cm.MODEL, max_price=cm.MAX_PRICE, send=send)
        ledger = CampaignLedger(folder / "ledger.sqlite", campaign_id=cm.CAMPAIGN)
        report = cm.run(transport, ledger, folder, spend, sleep=lambda _s: None)
        with self.assertRaisesRegex(ex.ExecutionBlocked, "no_replay"):
            cm.run(transport, ledger, folder, spend, sleep=lambda _s: None)
        return report, ledger, sent

    def test_the_run_asks_the_larger_model_the_current_question_64_times(self) -> None:
        report, ledger, sent = self.run_with()
        self.assertEqual((len(sent), report["status"], report["larger_model"]["found"], ledger.totals()["requests"]), (64, "COMPLETE", 32, 64))
        self.assertEqual({body["model"] for body in sent}, {cm.MODEL})
        self.assertTrue(all(json.loads(b["messages"][1]["content"])["input"]["next_step"] == wq.QUESTIONS["current"] for b in sent))
        self.assertEqual(report["baseline_20b"]["found"], 15)
        self.assertTrue(report["passes"])

    def test_a_rejected_json_is_an_error_and_the_run_goes_on(self) -> None:
        report, _, sent = self.run_with(reject_at=3)
        self.assertEqual((len(sent), report["status"], len(report["larger_model"]["invalid_output_ids"])), (64, "COMPLETE", 1))

    def test_any_other_failure_stops_and_does_not_pass(self) -> None:
        report, _, sent = self.run_with(fail_at=4)
        self.assertEqual((len(sent), report["status"], report["stop_reason"], report["passes"]), (4, "INCOMPLETE", "rate_limit", False))

    def test_the_worst_cost_fits_the_cap(self) -> None:
        self.assertLessEqual(worst_call(cm.MAX_PRICE) * cm.MAX_CALLS, cm.PAID_CAP_USD)
        self.assertIn(cm.AUTHORIZATION, cm.guard_files())


if __name__ == "__main__":
    unittest.main()
