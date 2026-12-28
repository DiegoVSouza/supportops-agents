"""The separate contradiction question inside the agent. Labelled fixtures, no network."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from scripts import campaign_execution as ex
from scripts import conflict_check as cc
from scripts import task_grader as tg
from scripts.openrouter_transport import WORST_CHECK, WORST_CALL, wire_agent, worst_agent
from supportops_agents.accounted_live import AccountedCoreClient, BoundaryError, WorkflowBinding, build_payload, conflict_payload
from supportops_agents.contracts import Ticket
from supportops_agents.core import CoreTriageRunner
from supportops_agents.records import CONFLICT, ENDLESS, SyntheticRecords, next_step

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "evals/datasets/records-dev-v8"
CASES, RECORDS = tg.load(DATA)
SOURCE = SyntheticRecords(DATA / "records.json")
BY_ID = {case["case_id"]: case for case in CASES}


class Script(ex.ReferenceTransport):
    """Answers the separate question with a fixed value and keeps what was sent."""

    def __init__(self, conflict: object = False, summary: str = "Order"):
        super().__init__(BY_ID, ROOT / "evals/graders/task-grader-v1/oracle-records-dev-v8.jsonl")
        self.conflict, self.summary, self.sent = conflict, summary, []

    def request(self, envelope: dict) -> dict:
        body = json.loads(envelope["payload"]["messages"][1]["content"])
        self.sent.append((envelope["call_index"], body))
        if "message" in body and self.conflict == "rejected":
            return {"status": "INCOMPLETE", "reason": "output_schema", "http_status": 400, "provider_error_code": "json_validate_failed", "attempt_id": "3" * 32}
        result = super().request(envelope)
        if "message" in body:
            result["content"] = json.dumps({"wishes": "x", "conflict": self.conflict})
        elif body["worker"] == "classifier" and not json.loads(result["content"])["escalate"]:
            result["content"] = json.dumps({"category": "shipping", "summary": self.summary, "escalate": ""})
        return result


class ConflictInCoreTests(unittest.TestCase):
    def ask(self, transport: Script, name: str = "p01-rc8-020", check: bool = True):
        case = BY_ID[name]
        client = AccountedCoreClient(transport, WorkflowBinding("p01-records-dev-v8", name, 1), conflict_check=check)
        return CoreTriageRunner().run(Ticket(name, "Synthetic support request", case["input"], case["customer_id"]), llm=client, records=SOURCE), client

    def step(self, transport: Script) -> str:
        return transport.sent[-1][1]["input"]["next_step"]

    def test_the_question_is_the_one_that_was_tested(self) -> None:
        text = BY_ID["p01-rc8-020"]["input"]
        self.assertEqual(conflict_payload(text), cc.check_payload(text))
        self.assertEqual(wire_agent(conflict_payload(text), cc.MODEL, cc.PRICE[cc.MODEL]), cc.encode_check(cc.check_payload(text), cc.MODEL, cc.PRICE[cc.MODEL]))

    def test_yes_makes_the_agent_ask_and_no_overrules_the_old_flag(self) -> None:
        yes = Script(True)
        result, client = self.ask(yes)
        self.assertIn("two wishes cannot both be done", self.step(yes))
        self.assertEqual([index for index, _ in yes.sent], [1, 5, 2, 3, 4])
        self.assertEqual([s.agent for s in result.trace], list(tg.WORKERS))
        self.assertTrue(result.trace[0].detail.endswith("[contradiction check: yes]"))
        self.assertEqual(len(client.receipts), 5)
        no = Script(False, summary=f"{CONFLICT} x")
        self.ask(no)
        self.assertNotIn("two wishes", self.step(no))
        self.assertIn("without end", next_step("other", f"{ENDLESS} x", [], "Repeat it.", False))

    def test_an_escalated_ticket_is_not_asked_and_only_the_message_is_sent(self) -> None:
        transport = Script(True)
        self.ask(transport, "p01-rc8-023")
        self.assertEqual([index for index, _ in transport.sent], [1])
        transport = Script(False)
        self.ask(transport)
        self.assertEqual(transport.sent[1][1], {"message": BY_ID["p01-rc8-020"]["input"]})

    def test_without_the_option_nothing_changes(self) -> None:
        transport = Script(True, summary=f"{CONFLICT} x")
        result, _ = self.ask(transport, check=False)
        self.assertEqual([index for index, _ in transport.sent], [1, 2, 3, 4])
        self.assertIn("two wishes", self.step(transport))
        self.assertEqual(result.trace[0].detail, f"{CONFLICT} x")

    def test_the_question_is_asked_once_and_only_after_the_classifier(self) -> None:
        client = AccountedCoreClient(Script(), WorkflowBinding("c", "p01-rc8-020", 1), conflict_check=True)
        with self.assertRaisesRegex(BoundaryError, "worker_order"):
            client.check_conflict("x")
        client = AccountedCoreClient(Script(), WorkflowBinding("c", "p01-rc8-020", 1), conflict_check=True)
        client.complete("classifier", {"ticket": {"description": "x"}})
        client.check_conflict("x")
        with self.assertRaisesRegex(BoundaryError, "worker_order"):
            client.check_conflict("x")

    def test_a_broken_answer_fails_the_trial_and_names_the_question(self) -> None:
        ex.use_campaign(ex.HOLDOUT2_CAMPAIGN)
        self.addCleanup(ex.use_campaign, ex.DEV_CAMPAIGN)
        for value, reason in (("yes", "worker_contract"), ("rejected", "output_schema")):
            with self.subTest(value=value):
                outcome, receipts = ex.run_core(BY_ID["p01-rc8-020"], Script(value), WorkflowBinding("c", "p01-rc8-020", 1), records=SOURCE)
                self.assertEqual((outcome.failure, outcome.failure_worker, outcome.agent_order, len(receipts)), (reason, "conflict_check", ["classifier"], 2))
                self.assertEqual(ex.rejected_model_json(outcome, receipts), "3" * 32 if value == "rejected" else None)

    def test_the_accounting_covers_five_calls_only_where_the_question_is_asked(self) -> None:
        self.addCleanup(ex.use_campaign, ex.DEV_CAMPAIGN)
        for campaign, calls in (("p01-records-dev-v8", 4), (ex.HOLDOUT2_CAMPAIGN, 5)):
            ex.use_campaign(campaign)
            self.assertEqual(ex.trial_reserve()["calls"], calls)
        calls, usd = ex.PAID_CAMPAIGNS[ex.HOLDOUT2_CAMPAIGN]
        self.assertEqual(calls, 42 * 5)
        self.assertLessEqual(42 * (4 * WORST_CALL + WORST_CHECK), usd)
        self.assertEqual(worst_agent(conflict_payload("x")), WORST_CHECK)
        self.assertEqual(worst_agent(build_payload("classifier", {"ticket": {"description": "x"}})), WORST_CALL)

    def test_the_whole_fixture_run_passes_with_the_question(self) -> None:
        ex.use_campaign("p01-records-dev-v8")
        self.addCleanup(ex.use_campaign, ex.DEV_CAMPAIGN)
        self.addCleanup(ex.CHECKED_CAMPAIGNS.discard, "p01-records-dev-v8")
        ex.CHECKED_CAMPAIGNS.add("p01-records-dev-v8")
        transport = ex.ReferenceTransport(BY_ID, ROOT / "evals/graders/task-grader-v1/oracle-records-dev-v8.jsonl")
        with tempfile.TemporaryDirectory() as temp:
            ex.execute_campaign(cases=CASES, runner=ex.FixtureTrialRunner(transport, SOURCE), out_dir=Path(temp), ledger_path=Path(temp) / "l.sqlite",
                                usage_reader=transport.usage_for, max_trials=24, min_gap_seconds=0, sleep=lambda _s: None, records=RECORDS)
            trials = ex.read_jsonl(Path(temp) / "trials.jsonl")
        self.assertEqual((sum(t["pass"] for t in trials), max(t["provider_calls"] for t in trials)), (24, 5))


if __name__ == "__main__":
    unittest.main()
