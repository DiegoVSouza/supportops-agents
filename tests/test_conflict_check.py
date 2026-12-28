from __future__ import annotations

import io
import json
import tempfile
import unittest
from pathlib import Path

from scripts import campaign_execution as ex
from scripts import conflict_check as cc
from scripts.campaign_ledger import CampaignLedger


class ConflictCheckTests(unittest.TestCase):
    """Labelled fixtures, no network."""

    def run_with(self, broken: dict[int, dict] | None = None, wrong: int = 0) -> tuple[dict, CampaignLedger, list[dict]]:
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        truth, sent, broken = {row["input"]: row for row in cc.phrases().values()}, [], broken or {}
        missed = {row["input"] for row in [r for r in cc.phrases().values() if r["contradiction"]][:wrong]}

        def send(request, timeout):
            sent.append(json.loads(request.data))
            if len(sent) in broken:
                return io.BytesIO(json.dumps(broken[len(sent)]).encode())
            asked = json.loads(sent[-1]["messages"][1]["content"])
            text = asked["message"] if "message" in asked else asked["input"]["ticket"]["description"]
            content = ({"wishes": "x", "conflict": truth[text]["contradiction"] and text not in missed} if "message" in asked
                       else {"category": "other", "summary": "Order", "escalate": ""})
            return io.BytesIO(json.dumps({"model": sent[-1]["model"], "provider": "Groq", "usage": {"prompt_tokens": 9, "completion_tokens": 9, "cost": 0.0001},
                                          "choices": [{"finish_reason": "stop", "message": {"content": json.dumps(content)}}]}).encode())

        senders = cc.transports("test-key", folder / "spend.jsonl", send=send)
        ledger = CampaignLedger(folder / "ledger.sqlite", campaign_id=cc.CAMPAIGN)
        report = cc.run(senders, ledger, folder, sleep=lambda _s: None)
        with self.assertRaisesRegex(ex.ExecutionBlocked, "no_replay"):
            cc.run(senders, ledger, folder, sleep=lambda _s: None)
        return report, ledger, sent

    def test_every_phrase_meets_every_variant_once_and_the_smaller_model_is_taken(self) -> None:
        report, ledger, sent = self.run_with()
        self.assertEqual((len(sent), report["status"], ledger.totals()["requests"], report["take"]), (192, "COMPLETE", 192, "check_20b"))
        self.assertEqual([sum(b["model"] == m and b["max_tokens"] == t for b in sent) for m, t in ((cc.MODEL, 256), (cc.MODEL, 1024), (cc.LARGER, 1024))], [64, 64, 64])
        self.assertEqual({b["reasoning_effort"] for b in sent if b["max_tokens"] == 1024}, {"medium"})
        self.assertFalse(report["current"]["passes"])
        self.assertTrue(all(b["provider"]["only"] == ["groq"] for b in sent))

    def test_the_line_is_29_of_32(self) -> None:
        self.assertEqual(self.run_with(wrong=3)[0]["take"], "check_20b")
        self.assertIsNone(self.run_with(wrong=4)[0]["take"])

    def test_rejected_json_is_an_error_and_another_failure_stops(self) -> None:
        rejected = {"error": {"code": 400, "metadata": {"provider_code": "json_validate_failed"}}}
        report, _, sent = self.run_with({2: rejected})
        self.assertEqual((len(sent), report["status"], len(report["check_20b"]["invalid_output_ids"])), (192, "COMPLETE", 1))
        report, _, sent = self.run_with({5: {"error": {"code": 429}}})
        self.assertEqual((len(sent), report["status"], report["stop_reason"], report["take"]), (5, "INCOMPLETE", "rate_limit", None))

    def test_phrases_are_balanced_new_fit_and_never_carry_the_label(self) -> None:
        rows = list(cc.phrases().values())
        self.assertEqual((len({r["input"] for r in rows}), sum(r["contradiction"] for r in rows), sum(r["language"] == "en" for r in rows)), (64, 32, 32))
        self.assertEqual([sum(r["kind"] == k for r in rows) for k in ("refund", "cancel")], [16, 16])
        older = " ".join(p.read_text(encoding="utf-8") for p in (cc.ROOT / "evals/datasets").glob("*/cases.jsonl") if p.parent.name.startswith(("records-dev", "wish-question")) and p.parent.name != "records-dev-v9").casefold()
        question = cc.QUESTION.casefold()
        for row in rows:
            self.assertNotIn(row["input"].casefold(), older)
            words = row["input"].casefold().split()
            self.assertFalse(any(" ".join(words[i:i + 4]) in question for i in range(len(words) - 3)), row["phrase_id"])
            cc.encode_check(cc.check_payload(row["input"]), cc.MODEL, cc.PRICE[cc.MODEL])
            self.assertNotIn("contradiction", json.dumps(cc.check_payload(row["input"])))

    def test_the_worst_cost_fits_the_cap(self) -> None:
        self.assertLessEqual(sum(cc.worst(name) * 64 for name in cc.VARIANTS), cc.PAID_CAP_USD)
        self.assertEqual(len(cc.calls()), cc.MAX_CALLS)


if __name__ == "__main__":
    unittest.main()
