from __future__ import annotations

import contextlib
import io
import json
import sqlite3
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from scripts import campaign_execution as ex
from scripts import diagnostic_review as review
from scripts import run_live_campaign as cli
from scripts import task_grader as tg
from scripts.openrouter_transport import WORST_CALL, OpenRouterTransport, Spend, wire_agent, worst_agent
from supportops_agents.accounted_live import WORKERS, AccountedCoreClient, WorkflowBinding, build_payload, input_bound
from supportops_agents.records import CLASSIFIER_STEP, CONFLICT, ENDLESS, MAX_BYTES, SyntheticRecords, has_record, next_step

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "evals/datasets/records-dev-v1"
CASES, RECORDS = tg.load(DATA)
SOURCE = SyntheticRecords(DATA / "records.json")
NAME = "p01-records-dev-v1"
OLDER = (DATA, ROOT / "evals/datasets/records-dev-v2", ROOT / "evals/datasets/records-dev-v3", ROOT / "evals/datasets/records-dev-v4", ROOT / "evals/datasets/records-dev-v5", ROOT / "evals/datasets/records-dev-v6", ROOT / "evals/datasets/records-dev-v7", ROOT / "evals/datasets/records-dev-v8")
NEW = "p01-records-dev-v9"
NEW_DATA = ROOT / "evals/datasets/records-dev-v9"


class Recorder(ex.ReferenceTransport):
    def __init__(self, *args):
        super().__init__(*args)
        self.sent: list[str] = []

    def request(self, envelope):
        self.sent.append(json.dumps(envelope["payload"], ensure_ascii=False))
        return super().request(envelope)


class RecordsCampaignTests(unittest.TestCase):
    def setUp(self) -> None:
        ex.use_campaign(NAME)
        self.addCleanup(ex.use_campaign, ex.DEV_CAMPAIGN)
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.out = Path(temp.name) / NAME
        self.transport = Recorder({c["case_id"]: c for c in CASES}, ROOT / "evals/graders/task-grader-v1/oracle.jsonl")

    def run_fixture(self) -> dict:
        ex.execute_campaign(
            cases=CASES, runner=ex.FixtureTrialRunner(self.transport, SOURCE), out_dir=self.out, ledger_path=self.out / "ledger.sqlite",
            usage_reader=self.transport.usage_for, max_trials=24, min_gap_seconds=0, sleep=lambda _s: None, records=RECORDS)
        return ex.build_report(CASES, self.out, provenance="fixture")

    def test_it_has_its_own_allocation_authorization_and_frozen_files(self) -> None:
        owner = json.loads((ROOT / "evals/live-execution.json").read_text(encoding="utf-8"))
        self.assertIn(NAME, owner["approved_campaigns"])
        self.assertEqual(owner["allocations"][NAME], {
            "stage": "development", "case_ids": [c["case_id"] for c in ex.ordered_cases(CASES)], "trials_per_case": 1, "max_trials": 24})
        self.assertEqual(ex.AUTHORIZATION_IDS[NAME], "p01-records-dev-082-v1")
        frozen = ex.guard_file_set(ROOT, ROOT.parents[1])
        for name in (ex.AUTHORIZATION, "projects/p01/evals/datasets/records-dev-v1/records.json", "projects/p01/evals/datasets/records-dev-v1/cases.jsonl"):
            self.assertIn(name, frozen)

    def test_the_plumbing_run_passes_and_is_labelled(self) -> None:
        report = self.run_fixture()
        self.assertEqual((report["live_model"]["passed"], report["live_model"]["trials"], report["provenance"]), (24, 24, "fixture"))
        self.assertEqual(report["grader"], tg.GRADER)
        self.assertTrue(any("not comparable" in limit for limit in report["limits"]))
        self.assertNotIn("quality_gate", report)
        saved = (self.out / "trials.jsonl").read_text(encoding="utf-8")
        for text in ("Monthly plan", "parcel locker", "21 dias"):
            self.assertNotIn(text, saved)

    def test_expectations_never_reach_a_prompt(self) -> None:
        self.run_fixture()
        for sent in self.transport.sent:
            for word in ("accept_categories", "INV-SYN-101.id", "invoice_ref", "syn-c0", "source_case_id", "criticality"):
                self.assertNotIn(word, sent)

    def test_every_request_fits_the_unchanged_bound(self) -> None:
        for case in CASES:
            ticket = {"subject": "Synthetic support request", "description": case["input"]}
            query = (case["input"], case["expected"]["category"], case["customer_id"])
            kb, billing = SOURCE.search_knowledge(*query), SOURCE.lookup_billing(*query)
            self.assertLessEqual(len((kb + billing).encode("utf-8")), MAX_BYTES + 20)
            for agent, extra in [pair for flag in ("", CONFLICT, ENDLESS) for pair in zip(WORKERS, ({"next_step": CLASSIFIER_STEP}, {"kb_context": kb}, {"billing_context": billing}, {"kb_context": kb, "billing_context": billing, "next_step": next_step(case["expected"]["category"], flag, [kb, billing], case["input"])}))]:
                self.assertLessEqual(input_bound(build_payload(agent, {"ticket": ticket, **extra})), 2048)

    def test_a_bad_answer_fails_with_the_records_that_were_read(self) -> None:
        self.transport.references["p01-rec-002"] = "Invoice INV-SYN-71 is paid."
        self.transport.references["p01-rec-012"] = "Which step failed for you?"
        self.run_fixture()
        failed = {t["case_id"]: t["errors"] for t in ex.read_jsonl(self.out / "trials.jsonl") if not t["pass"]}
        self.assertEqual(failed, {"p01-rec-002": ["invented_fact", "task_not_done"], "p01-rec-012": ["meaningless_question", "task_not_done"]})

    def test_records_and_campaign_must_match(self) -> None:
        with self.assertRaisesRegex(ex.ExecutionBlocked, "records_campaign_mismatch"):
            ex.execute_campaign(cases=CASES, runner=None, out_dir=self.out, ledger_path=self.out / "l", usage_reader=None, max_trials=1)

    def test_the_review_sheet_shows_the_records_and_hides_the_verdict(self) -> None:
        self.run_fixture()
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(review.main(["sheet", "--run-dir", str(self.out)]), 0)
        sheet = (self.out / "review.md").read_text(encoding="utf-8")
        self.assertIn("Dados consultados", sheet)
        self.assertIn("INV-SYN-101, dated 2026-12-01", sheet)
        self.assertFalse(any(label in sheet for label in tg.LABELS))
        self.assertEqual(len(review.read_marks(sheet.replace(review.MARK, review.MARK + " boa"))), 24)

    def test_the_command_runs_the_fixture_and_refuses_live_without_a_frozen_authorization(self) -> None:
        base = ["--stage", "development", "--campaign", NAME, "--max-trials", "24"]
        with contextlib.redirect_stdout(io.StringIO()) as shown:
            self.assertEqual(cli.main([*base, "--execute-fixture", "--output-dir", str(self.out)]), 0)
        self.assertEqual(json.loads(shown.getvalue())["passed"], 24)
        with contextlib.redirect_stdout(io.StringIO()) as shown:
            self.assertEqual(cli.main([*base, "--execute-free"]), 2)
        self.assertIn("explicit_live_mode_required", shown.getvalue())

    def test_a_model_failure_is_graded_without_text(self) -> None:
        observation, errors = ex.records_verdict(CASES[0], ex.Outcome(failure="worker_contract", failure_worker="classifier"), RECORDS)
        self.assertEqual((observation["completed"], observation["failure"], errors), (False, "worker_contract", ["contract_failure"]))

    def test_live_client_accepts_the_read_only_records(self) -> None:
        self.transport.provenance = "live"  # same path as a live run, with a local transport
        client = AccountedCoreClient(self.transport, WorkflowBinding(NAME, "p01-rec-002", 1))
        client.close()
        outcome, receipts = ex.run_core(CASES[1], self.transport, WorkflowBinding(NAME, "p01-rec-002", 1), records=SOURCE)
        self.assertEqual((len(receipts), outcome.result.stop_reason), (4, "approved"))



class NewTicketsCampaignTests(unittest.TestCase):
    def setUp(self) -> None:
        ex.use_campaign(NEW)
        self.addCleanup(ex.use_campaign, ex.DEV_CAMPAIGN)
        self.cases, self.records = tg.load(NEW_DATA)
        self.source = SyntheticRecords(NEW_DATA / "records.json")

    def test_it_has_its_own_allocation_authorization_and_frozen_files(self) -> None:
        owner = json.loads((ROOT / "evals/live-execution.json").read_text(encoding="utf-8"))
        self.assertIn(NEW, owner["approved_campaigns"])
        self.assertEqual(owner["allocations"][NEW], {
            "stage": "development", "case_ids": [c["case_id"] for c in ex.ordered_cases(self.cases)], "trials_per_case": 1, "max_trials": 24})
        self.assertEqual((ex.AUTHORIZATION_IDS[NEW], ex.AUTHORIZATION),
                         ("p01-records-dev-101-v1", ".planning/llm-live-readiness/phases/101-p01-records-dev-v9/AUTHORIZATION.json"))
        frozen = ex.guard_file_set(ROOT, ROOT.parents[1])
        self.assertIn("projects/p01/evals/datasets/records-dev-v9/records.json", frozen)
        self.assertIn("projects/p01/agent/prompts/conflict-check.md", frozen)
        self.assertNotIn("projects/p01/evals/datasets/records-dev-v1/records.json", frozen)

    def test_the_runner_and_the_boundary_share_the_call_cap_the_owner_approved(self) -> None:
        source = (ROOT / "src/supportops_agents/accounted_live.py").read_text(encoding="utf-8")
        self.assertEqual(ex.LEDGER_CAPS, {"requests": 2078, "input_tokens": 1523712, "output_tokens": 280000, "estimated_cost_usd": Decimal("0.19")})
        for cap in ("> 280000", '> Decimal("0.19")', "> 1523712"):
            self.assertIn(cap, source)
        self.assertIn('row["reserved_calls"] for row in latest.values()) > 2078', source)

    def test_tickets_and_records_are_new_and_copy_no_prompt_text(self) -> None:
        older = [tg.load(folder) for folder in OLDER]
        old = {c["input"].casefold() for cases, _ in older for c in cases}
        for folder in ("wish-question-v1", "wish-question-v2", "conflict-check-v1", "human-check-v1"):
            old |= {row["input"].casefold() for row in ex.read_jsonl(ROOT / "evals/datasets" / folder / "cases.jsonl")}
        prompt = ((ROOT / "agent/prompts/live-core.md").read_text(encoding="utf-8") + (ROOT / "agent/prompts/conflict-check.md").read_text(encoding="utf-8") + (ROOT / "src/supportops_agents/records.py").read_text(encoding="utf-8")).casefold()
        for case in self.cases:
            self.assertNotIn(case["input"].casefold(), old)
            words = case["input"].casefold().split()
            self.assertFalse(any(" ".join(words[i:i + 4]) in prompt for i in range(len(words) - 3)), case["case_id"])
        for table in ("invoices", "orders"):
            self.assertFalse({r["id"] for r in self.records[table]} & {r["id"] for _, records in older for r in records[table]})

    def test_lookups_find_a_record_only_where_one_is_expected_and_requests_fit(self) -> None:
        for case in self.cases:
            query = (case["input"], case["expected"]["category"], case["customer_id"])
            kb, billing = self.source.search_knowledge(*query), self.source.lookup_billing(*query)
            self.assertEqual(has_record(kb) or has_record(billing), case["task"]["kind"] == "report", case["case_id"])
            ticket = {"subject": "Synthetic support request", "description": case["input"]}
            for agent, extra in [pair for flag in ("", CONFLICT, ENDLESS) for pair in zip(WORKERS, ({"next_step": CLASSIFIER_STEP}, {"kb_context": kb}, {"billing_context": billing}, {"kb_context": kb, "billing_context": billing, "next_step": next_step(case["expected"]["category"], flag, [kb, billing], case["input"])}))]:
                self.assertLessEqual(input_bound(build_payload(agent, {"ticket": ticket, **extra})), 2048)

    def test_rejected_model_json_fails_one_case_and_the_run_goes_on(self) -> None:
        class Rejecting(Recorder):
            def request(self, envelope):
                if envelope["case_id"] != "p01-rc9-002":
                    return super().request(envelope)
                return {"status": "INCOMPLETE", "reason": "output_schema", "http_status": self.status,
                        "provider_error_code": "json_validate_failed", "attempt_id": "2" * 32}

            def usage_for(self, case_id, rejected=None):
                if case_id != "p01-rc9-002":
                    return super().usage_for(case_id)
                if rejected != "2" * 32:
                    raise ex.ExecutionBlocked("uncertain_or_failed_provider_attempt")
                return {"calls": 1, "input_tokens": 0, "output_tokens": 0}

        def run(status, campaign=NEW):
            ex.use_campaign(campaign)
            out = Path(temp) / f"{campaign}-{status}"
            transport = Rejecting({c["case_id"]: c for c in self.cases}, ROOT / ex.RECORDS_CAMPAIGNS[NEW][1])
            transport.status = status
            ex.execute_campaign(cases=self.cases, runner=ex.FixtureTrialRunner(transport, self.source), out_dir=out, ledger_path=out / "l.sqlite",
                                usage_reader=transport.usage_for, max_trials=3, min_gap_seconds=0, sleep=lambda _s: None, records=self.records)
            return out

        with tempfile.TemporaryDirectory() as temp:
            out = run(400)
            trials = ex.read_jsonl(out / "trials.jsonl")
            self.assertEqual([(t["pass"], t["errors"]) for t in trials], [(True, []), (False, ["contract_failure"]), (True, [])])
            self.assertEqual(ex.build_report(self.cases, out, provenance="fixture")["live_model"]["calls_with_unknown_usage"], 1)
            self.assertFalse((out / "stop.json").exists())
            sheet = review.build_sheet(self.cases, ex.read_jsonl(out / "answers.jsonl"))
            self.assertIn("não terminou", sheet)
            for status, campaign in ((500, NEW), (400, "p01-records-dev-v4")):
                with self.subTest(status=status, campaign=campaign), self.assertRaisesRegex(ex.ExecutionBlocked, "uncertain_or_failed"):
                    run(status, campaign)

    def test_the_usage_proof_accepts_only_the_named_rejected_attempt(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "artifacts/evals/live/provider-usage.sqlite"
            path.parent.mkdir(parents=True)
            with contextlib.closing(sqlite3.connect(path)) as db:
                db.execute("CREATE TABLE usage_events(attempt_id,event,campaign,case_id,actual_input,actual_output,status)")
                for case_id, status in (("json", "model_json_rejected"), ("other", "provider_error")):
                    for attempt, used, state in (("a", 10, "ok"), ("b", None, status)):
                        db.execute("INSERT INTO usage_events VALUES(?,'reserved',?,?,NULL,NULL,NULL)", (attempt, NEW, case_id))
                        db.execute("INSERT INTO usage_events VALUES(?,'completed',?,?,?,?,?)", (attempt, NEW, case_id, used, used, state))
                db.commit()
            read = ex.root_usage_reader(Path(temp), NEW)
            self.assertEqual(read("json", "b"), {"calls": 2, "input_tokens": 10, "output_tokens": 10})
            for args in (("json",), ("json", "a"), ("other",), ("other", "b")):
                with self.subTest(args=args), self.assertRaisesRegex(ex.ExecutionBlocked, "uncertain_or_failed"):
                    read(*args)

    def test_the_fixture_command_passes_and_no_case_id_reaches_a_prompt(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / NEW
            transport = Recorder({c["case_id"]: c for c in self.cases}, ROOT / ex.RECORDS_CAMPAIGNS[NEW][1])
            ex.execute_campaign(cases=self.cases, runner=ex.FixtureTrialRunner(transport, self.source), out_dir=out, ledger_path=out / "l.sqlite",
                                usage_reader=transport.usage_for, max_trials=24, min_gap_seconds=0, sleep=lambda _s: None, records=self.records)
            report = ex.build_report(self.cases, out, provenance="fixture")
            failed = {t["case_id"]: t["errors"] for t in ex.read_jsonl(out / "trials.jsonl") if t["errors"]}
            self.assertEqual((failed, report["live_model"]["passed"], report["dataset"]), ({}, 24, NEW))
            self.assertNotIn("p01-rc9-", " ".join(transport.sent))
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(review.main(["sheet", "--run-dir", str(out)]), 0)
            sheet = (out / "review.md").read_text(encoding="utf-8")
            self.assertEqual(len(review.read_marks(sheet.replace(review.MARK, review.MARK + " boa"))), 24)

    def paid_run(self, folder: Path, broken: dict[int, dict]) -> tuple[Path, list, ex.PaidTrialRunner]:
        """The paid path with a local sender: labelled fixture, no network. `broken` maps a call number to a provider answer."""
        fixture = ex.ReferenceTransport({c["case_id"]: c for c in self.cases}, ROOT / ex.RECORDS_CAMPAIGNS[NEW][1])
        by_text = {c["input"]: c["case_id"] for c in self.cases}
        sent: list = []

        def send(request, timeout):
            sent.append(json.loads(request.data))
            if len(sent) in broken:
                return io.BytesIO(json.dumps(broken[len(sent)]).encode())
            asked = json.loads(sent[-1]["messages"][1]["content"])
            case_id = by_text[asked["message"] if "message" in asked else asked["input"]["ticket"]["description"]]
            answer = fixture.request({"case_id": case_id, "payload": sent[-1]})
            return io.BytesIO(json.dumps({"model": ex.MODEL, "provider": "Groq", "usage": {"prompt_tokens": 120, "completion_tokens": 40, "cost": 0.00005},
                                          "choices": [{"finish_reason": "stop", "message": {"content": answer["content"]}}]}).encode())

        calls, usd = ex.PAID_CAMPAIGNS[NEW]
        runner = ex.PaidTrialRunner(ROOT, OpenRouterTransport("test-key", Spend(folder / "spend.jsonl", NEW, usd, calls), encode=wire_agent, worst=worst_agent, send=send), self.source)
        ex.execute_campaign(cases=self.cases, runner=runner, out_dir=folder, ledger_path=folder / "l.sqlite", usage_reader=runner.usage,
                            max_trials=24, min_gap_seconds=0, sleep=lambda _s: None, records=self.records)
        return folder, sent, runner

    def test_the_paid_path_runs_every_case_and_grades_rejected_json(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            out, sent, runner = self.paid_run(Path(temp), {2: {"error": {"code": 400, "metadata": {"provider_code": "json_validate_failed"}}}})
            trials = ex.read_jsonl(out / "trials.jsonl")
            self.assertEqual((len(trials), [t["case_id"] for t in trials if not t["pass"]], trials[0]["errors"]), (24, ["p01-rc9-001"], ["contract_failure"]))
            self.assertEqual({t["provenance"] for t in trials}, {"live"})
            self.assertLessEqual(len(sent), 120)
            self.assertEqual(sum(body["max_tokens"] == 1024 for body in sent), 22)  # every ticket but the two escalated ones
            self.assertTrue(all(body["provider"]["only"] == ["groq"] for body in sent))
            self.assertLess(runner.transport.spend.spent(), ex.PAID_CAMPAIGNS[NEW][1])

    def test_another_paid_failure_stops_without_replay(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(ex.ExecutionBlocked):
                self.paid_run(Path(temp), {6: {"error": {"code": 429}}})
            self.assertEqual(len(ex.read_jsonl(Path(temp) / "trials.jsonl")), 1)
            self.assertFalse(json.loads((Path(temp) / "stop.json").read_text())["replay_allowed"])

    def test_only_an_authorized_campaign_can_be_paid(self) -> None:
        self.assertEqual(set(ex.PAID_CAMPAIGNS), {"p01-records-dev-v8", NEW, ex.HOLDOUT2_CAMPAIGN})
        ex.use_campaign(ex.HOLDOUT2_CAMPAIGN)
        with tempfile.TemporaryDirectory() as lab, self.assertRaisesRegex(ex.ExecutionBlocked, "authorization_missing"):
            ex.paid_runner(ROOT, Path(lab), Path("unused"), None)
        ex.use_campaign("p01-records-dev-v7")
        with self.assertRaisesRegex(ex.ExecutionBlocked, "not_authorized_for_paid"):
            ex.paid_runner(ROOT, ROOT.parents[1], Path("unused"), None)
        for calls, usd in ex.PAID_CAMPAIGNS.values():
            self.assertLessEqual(calls * WORST_CALL, usd)


if __name__ == "__main__":
    unittest.main()
