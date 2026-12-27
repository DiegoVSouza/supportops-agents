from __future__ import annotations

import io
import json
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from urllib.error import HTTPError

from scripts import wish_question as wq
from scripts.openrouter_transport import WORST_CALL, OpenRouterTransport, Spend
from supportops_agents.accounted_live import MODEL, BoundaryError

GOOD = {"model": MODEL, "provider": "Groq", "usage": {"prompt_tokens": 400, "completion_tokens": 90, "cost": 0.0001},
        "choices": [{"finish_reason": "stop", "message": {"content": '{"category":"other","summary":"s","escalate":""}'}}]}
REJECTED = {"error": {"code": 400, "message": "Provider returned error", "metadata": {
    "provider_name": "Groq", "raw": json.dumps({"error": {"code": "json_validate_failed", "failed_generation": "private"}})}}}


class TransportTests(unittest.TestCase):
    """Labelled fixtures, no network."""

    def setUp(self) -> None:
        self.path = Path(self.enterContext(tempfile.TemporaryDirectory())) / "spend.jsonl"
        self.sent: list = []

    def make(self, body: dict, status: int = 200, cap: str = "0.10", calls: int = 128) -> OpenRouterTransport:
        def send(request, timeout):
            self.sent.append(request)
            raw = json.dumps(body).encode()
            if status != 200:
                raise HTTPError(request.full_url, status, "error", {}, io.BytesIO(raw))
            return io.BytesIO(raw)

        return OpenRouterTransport("test-key", Spend(self.path, wq.CAMPAIGN, Decimal(cap), calls), send=send)

    def ask(self, transport: OpenRouterTransport, index: int = 1, case_id: str = "p01-wr-01") -> dict:
        return transport.request({"case_id": case_id, "call_index": index, "payload": wq.payload("Cancel it.", "wishes"), "timeout_seconds": 20})

    def test_the_request_is_pinned_to_groq_and_capped(self) -> None:
        transport = self.make(GOOD)
        result = self.ask(transport)
        body = json.loads(self.sent[0].data)
        self.assertEqual((body["provider"]["only"], body["provider"]["allow_fallbacks"], body["max_tokens"]), (["groq"], False, 256))
        self.assertEqual((body["model"], body["temperature"], body["include_reasoning"], "max_completion_tokens" in body), (MODEL, 0, False, False))
        self.assertEqual((result["status"], transport.spend.spent()), ("ok", Decimal("0.0001")))
        self.assertEqual(transport.spend.usage("p01-wr-01"), {"calls": 1, "input_tokens": 400, "output_tokens": 90})
        self.assertNotIn("test-key", self.path.read_text())

    def test_invalid_model_json_is_told_apart_and_keeps_the_worst_cost(self) -> None:
        coded = {"error": {"code": 400, "message": "x", "metadata": {"provider_code": "json_validate_failed"}}}
        for index, (body, status) in enumerate(((REJECTED, 400), (REJECTED, 200), (coded, 400)), 1):
            transport = self.make(body, status)
            result = self.ask(transport, case_id=f"case-{index}")
            self.assertEqual((result["http_status"], result["provider_error_code"]), (400, "json_validate_failed"))
            self.assertEqual(transport.spend.usage(f"case-{index}", result["attempt_id"])["calls"], 1)
            self.assertEqual(transport.spend.spent(), index * WORST_CALL)
        self.assertNotIn("private", self.path.read_text())

    def test_other_failures_stop(self) -> None:
        plain = {"error": {"code": 400, "message": "json_validate_failed", "metadata": {}}}
        other = {**GOOD, "provider": "DeepInfra"}
        no_cost = {**GOOD, "usage": {"prompt_tokens": 4, "completion_tokens": 9}}
        cases = ((plain, 400, "request_schema"), ({"error": {"code": 429}}, 429, "rate_limit"), (other, 200, "model_access"), (no_cost, 200, "accounting"), ({}, 200, "transport"))
        for index, (body, status, reason) in enumerate(cases, 1):
            transport = self.make(body, status)
            result = self.ask(transport, case_id=f"case-{index}")
            self.assertEqual((result["status"], result["reason"]), ("INCOMPLETE", reason))
            self.assertNotIn("provider_error_code", result)
            with self.assertRaises(BoundaryError):
                transport.spend.usage(f"case-{index}")

    def test_caps_and_replays_are_refused_before_sending(self) -> None:
        transport = self.make(GOOD)
        self.ask(transport)
        for blocked in (transport, self.make(GOOD, calls=1), self.make(GOOD, cap=str(WORST_CALL))):
            with self.assertRaises(BoundaryError):
                self.ask(blocked, 1 if blocked is transport else 2)
        self.assertEqual(len(self.sent), 1)
        self.assertLessEqual(WORST_CALL * wq.MAX_CALLS, wq.PAID_CAP_USD)


if __name__ == "__main__":
    unittest.main()
