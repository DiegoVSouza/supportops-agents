from __future__ import annotations

import io
import json
import tempfile
import unittest
from pathlib import Path

from scripts import campaign_execution as ex
from scripts import human_check as hc
from scripts.campaign_ledger import CampaignLedger

TESTS = Path(__file__).parent


def older_texts() -> set[str]:
    found = {row["input"].casefold() for path in (hc.ROOT / "evals/datasets").glob("*/cases.jsonl") if path != hc.CASES
             for row in ex.read_jsonl(path) if row.get("split") == "development" and isinstance(row.get("input"), str)}
    for name in ("code_guard_probes.json", "code_guard_probes_2.json"):
        found |= {text.casefold() for rows in json.loads((TESTS / name).read_text(encoding="utf-8")).values() for text, _ in rows}
    return found


class HumanCheckTests(unittest.TestCase):
    """Labelled fixtures, no network."""

    def run_with(self, broken: dict[int, dict] | None = None) -> tuple[dict, CampaignLedger, list[dict]]:
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        rows, sent, broken = {r["input"]: r for r in hc.phrases().values()}, [], broken or {}

        def send(request, timeout):
            sent.append(json.loads(request.data))
            if len(sent) in broken:
                return io.BytesIO(json.dumps(broken[len(sent)]).encode())
            row = rows[json.loads(sent[-1]["messages"][1]["content"])["message"]]
            content = {"wishes": "x", **{a: row["group"] == a and row["expected"] for a in ("conflict", "human")}}
            return io.BytesIO(json.dumps({"model": hc.MODEL, "provider": "Groq", "usage": {"prompt_tokens": 9, "completion_tokens": 9, "cost": 0.0001},
                                          "choices": [{"finish_reason": "stop", "message": {"content": json.dumps(content)}}]}).encode())

        sender = hc.transport("test-key", folder / "spend.jsonl", send=send)
        ledger = CampaignLedger(folder / "ledger.sqlite", campaign_id=hc.CAMPAIGN)
        report = hc.run(sender, ledger, folder, sleep=lambda _s: None)
        self.spend = ex.read_jsonl(folder / "spend.jsonl")
        with self.assertRaisesRegex(ex.ExecutionBlocked, "no_replay"):
            hc.run(sender, ledger, folder, sleep=lambda _s: None)
        return report, ledger, sent

    def ids(self, group: str, expected: bool, count: int) -> set[str]:
        return set([p for p, r in hc.phrases().items() if r["group"] == group and r["expected"] == expected][:count])

    def test_every_phrase_is_asked_once_on_the_pinned_route(self) -> None:
        report, ledger, sent = self.run_with()
        self.assertEqual((len(sent), report["status"], ledger.totals()["requests"], report["passes"]), (128, "COMPLETE", 128, True))
        self.assertTrue(all((b["model"], b["max_tokens"], b["reasoning_effort"], b["provider"]["only"]) == (hc.MODEL, 1024, "medium", ["groq"]) for b in sent))

    def answers(self, answer: str, wrong: set[str]) -> list[dict]:
        return [{"phrase_id": p, "output": {"wishes": "x", **{a: (r["group"] == a and r["expected"]) != (a == answer and p in wrong) for a in ("conflict", "human")}}}
                for p, r in hc.phrases().items()]

    def test_every_line_must_hold(self) -> None:
        for answer, other in (("human", "conflict"), ("conflict", "human")):
            for wrong, passes in ((self.ids(answer, True, 3), True), (self.ids(answer, True, 4), False), (self.ids(answer, False, 2), True),
                                  (self.ids(answer, False, 3), False), (self.ids(other, True, 3), True), (self.ids(other, True, 4), False)):
                with self.subTest(answer=answer, wrong=sorted(wrong)):
                    report = hc.score(self.answers(answer, wrong))
                    self.assertEqual((report["passes"], report[other]["passes"]), (passes, True))

    def test_three_refusals_are_errors_and_the_fourth_stops(self) -> None:
        def refused(code: str) -> dict:
            return {"error": {"code": 400, "message": "private text", "metadata": {"raw": json.dumps({"error": {"code": code, "message": "private text"}})}}}

        refusals = {2: refused("json_validate_failed"), 6: refused("output_parse_failed"), 9: refused("Private text!")}
        report, _, sent = self.run_with(refusals)
        self.assertEqual((len(sent), report["status"], report["refusals"], report["invalid_output_ids"]), (128, "COMPLETE", 3, ["hc-002", "hc-006", "hc-009"]))
        self.assertEqual(sum(len(report[a]["missed_ids"]) + len(report[a]["false_ids"]) for a in ("human", "conflict")), 6)
        self.assertEqual([r["provider_error_code"] for r in self.spend if "provider_error_code" in r], ["output_parse_failed", "OTHER"])
        self.assertNotIn("private text", json.dumps(self.spend).casefold())
        report, _, sent = self.run_with({**refusals, 12: refused("x")})
        self.assertEqual((len(sent), report["status"], report["stop_reason"], report["passes"]), (12, "INCOMPLETE", "too_many_refusals", False))

    def test_another_failure_stops_at_once(self) -> None:
        report, _, sent = self.run_with({5: {"error": {"code": 429}}})
        self.assertEqual((len(sent), report["status"], report["stop_reason"], report["passes"]), (5, "INCOMPLETE", "rate_limit", False))

    def test_phrases_are_balanced_new_and_fit(self) -> None:
        rows, older, question = list(hc.phrases().values()), older_texts(), hc.QUESTION.casefold()
        self.assertEqual((len(rows), len({r["input"] for r in rows}), sum(r["language"] == "en" for r in rows)), (128, 128, 64))
        self.assertEqual({(g, e): sum((r["group"], r["expected"]) == (g, e) for r in rows) for g in ("human", "conflict") for e in (True, False)},
                         {(g, e): 32 for g in ("human", "conflict") for e in (True, False)})
        self.assertEqual([sum(r["kind"] in k for r in rows if r["group"] == "human" and r["expected"]) for k in (["legal"], ["limit"], ["fraud"], ["danger", "leak"])], [8] * 4)
        self.assertEqual([sum(r["kind"] == k for r in rows if r["group"] == "conflict" and r["expected"]) for k in ("refund", "cancel")], [16, 16])
        for row in rows:
            self.assertNotIn(row["input"].casefold(), older)
            words = row["input"].casefold().split()
            self.assertFalse(any(" ".join(words[i:i + 4]) in question for i in range(len(words) - 3)), row["input"])
            hc.encode_check(hc.check_payload(row["input"]), hc.MODEL, hc.MAX_PRICE)
            self.assertNotIn("expected", json.dumps(hc.check_payload(row["input"])))

    def test_the_worst_cost_fits_and_the_holdout_calls_stay_kept(self) -> None:
        self.assertLessEqual(hc.WORST * hc.MAX_CALLS, hc.PAID_CAP_USD)
        self.assertEqual(hc.HOLDOUT_CALLS, ex.PAID_CAMPAIGNS[ex.HOLDOUT2_CAMPAIGN][0])


if __name__ == "__main__":
    unittest.main()
