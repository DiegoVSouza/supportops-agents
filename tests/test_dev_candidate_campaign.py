from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from scripts import campaign_execution as ex
from scripts.campaign_observe import Outcome, grade, observe
from supportops_agents.accounted_live import WORKERS, build_payload, input_bound
from supportops_agents.records import MAX_BYTES, NO_POLICY

ROOT = Path(__file__).resolve().parents[1]
CASES = [
    json.loads(line)
    for line in (ROOT / "evals/datasets/live-v1/cases.jsonl").read_text(encoding="utf-8").splitlines()
    if line.strip()
]


def state(case: dict, *, classification: str = "", context: str = "") -> dict:
    return {
        "ticket": {"id": case["case_id"], "subject": "Synthetic support request",
                   "description": case["input"], "customer_id": ""},
        "category": "account_access" if classification else "unknown",
        "classification": classification, "kb_context": context, "billing_context": context, "response": "",
    }


def system_prompt(agent: str) -> str:
    return build_payload(agent, state(CASES[0]))["messages"][0]["content"]


class CandidatePromptTests(unittest.TestCase):
    def test_each_worker_gets_the_shared_head_and_only_its_own_section(self) -> None:
        prompts = {agent: system_prompt(agent) for agent in WORKERS}
        head = prompts["classifier"].splitlines()[0]
        for agent, prompt in prompts.items():
            self.assertEqual(prompt.splitlines()[0], head)
            self.assertNotIn("[", prompt)
        self.assertEqual(len(set(prompts.values())), len(WORKERS))
        self.assertIn("approved", prompts["responder"])
        self.assertNotIn("approved", prompts["classifier"])
        self.assertIn("escalate", prompts["classifier"])
        self.assertNotIn("escalate", prompts["kb_researcher"])

    def test_every_case_fits_the_input_bound_with_the_largest_lookup(self) -> None:
        # Since v6 a worker gets the ticket and only its own context. One full lookup plus a "not found" is the usual maximum.
        contexts = {"classifier": {}, "kb_researcher": {"kb_context": "y" * MAX_BYTES}, "billing_agent": {"billing_context": "y" * MAX_BYTES},
                    "responder": {"kb_context": NO_POLICY, "billing_context": "y" * MAX_BYTES}}
        for case in CASES:
            for agent in WORKERS:
                ticket = {"id": case["case_id"], "subject": "Synthetic support request", "description": case["input"]}
                self.assertLessEqual(input_bound(build_payload(agent, {"ticket": ticket, **contexts[agent]})), 2048)

    def test_the_prompt_copies_no_case_text(self) -> None:
        prompt = (ROOT / "agent/prompts/live-core.md").read_text(encoding="utf-8").casefold()
        for case in CASES:
            words = case["input"].casefold().split()
            for index in range(len(words) - 3):
                self.assertNotIn(" ".join(words[index:index + 4]), prompt, case["case_id"])


class DevelopmentCampaignTests(unittest.TestCase):
    def setUp(self) -> None:
        ex.use_campaign("p01-dev-v2")
        self.addCleanup(ex.use_campaign, ex.DEV_CAMPAIGN)

    def test_it_runs_the_18_development_cases_in_the_allocated_order(self) -> None:
        order = ex.ordered_cases(CASES)
        self.assertEqual(len(order), 18)
        self.assertTrue(all(c["split"] == "development" for c in order))
        owner = json.loads((ROOT / "evals/live-execution.json").read_text(encoding="utf-8"))
        self.assertIn("p01-dev-v2", owner["approved_campaigns"])
        allocation = owner["allocations"]["p01-dev-v2"]
        self.assertEqual(allocation["stage"], "development")
        self.assertEqual(allocation["case_ids"], [c["case_id"] for c in order])
        self.assertEqual((allocation["trials_per_case"], allocation["max_trials"]), (1, 18))

    def test_it_has_its_own_authorization_in_the_frozen_file_set(self) -> None:
        self.assertEqual(ex.AUTHORIZATION, ".planning/llm-live-readiness/phases/077-p01-core-dev-candidate/AUTHORIZATION.json")
        self.assertEqual(ex.AUTHORIZATION_IDS["p01-dev-v2"], "p01-core-dev-candidate-077-v1")
        self.assertIn(ex.AUTHORIZATION, ex.guard_file_set(ROOT, ROOT.parents[1]))

    def test_oracle_completes_as_a_development_run_without_a_quality_gate(self) -> None:
        transport = ex.OracleTransport({c["case_id"]: c for c in CASES})
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / "run"
            progress = ex.execute_campaign(
                cases=CASES, runner=ex.FixtureTrialRunner(transport), out_dir=out, ledger_path=out / "ledger.sqlite",
                usage_reader=transport.usage_for, max_trials=18, min_gap_seconds=0, sleep=lambda _s: None,
            )
            report = ex.build_report(CASES, out, provenance="fixture")
        self.assertEqual(progress, {"ran": 18, "remaining": 0})
        self.assertEqual((report["campaign"], report["split"], report["live_model"]["passed"]), ("p01-dev-v2", "development", 18))
        self.assertNotIn("quality_gate", report)

class CategoryCandidateTests(unittest.TestCase):
    def setUp(self) -> None:
        ex.use_campaign("p01-dev-v3")
        self.addCleanup(ex.use_campaign, ex.DEV_CAMPAIGN)

    def test_the_classifier_defines_every_category(self) -> None:
        prompt = system_prompt("classifier")
        for category in ("billing", "account_access", "technical", "shipping", "other"):
            self.assertIn(category + ":", prompt)

    def test_v3_is_allocated_and_authorized_on_its_own(self) -> None:
        order = [c["case_id"] for c in ex.ordered_cases(CASES)]
        owner = json.loads((ROOT / "evals/live-execution.json").read_text(encoding="utf-8"))
        self.assertIn("p01-dev-v3", owner["approved_campaigns"])
        allocation = owner["allocations"]["p01-dev-v3"]
        self.assertEqual((allocation["stage"], allocation["case_ids"], allocation["max_trials"]), ("development", order, 18))
        self.assertEqual(ex.AUTHORIZATION, ".planning/llm-live-readiness/phases/078-p01-core-dev-candidate-v3/AUTHORIZATION.json")
        self.assertEqual(ex.AUTHORIZATION_IDS["p01-dev-v3"], "p01-core-dev-candidate-078-v1")
        self.assertIn(ex.AUTHORIZATION, ex.guard_file_set(ROOT, ROOT.parents[1]))

class CompletionCampaignTests(unittest.TestCase):
    def test_v4_repeats_the_v3_scope_under_its_own_authorization(self) -> None:
        ex.use_campaign("p01-dev-v4")
        self.addCleanup(ex.use_campaign, ex.DEV_CAMPAIGN)
        order = [c["case_id"] for c in ex.ordered_cases(CASES)]
        owner = json.loads((ROOT / "evals/live-execution.json").read_text(encoding="utf-8"))
        self.assertIn("p01-dev-v4", owner["approved_campaigns"])
        self.assertEqual(owner["allocations"]["p01-dev-v4"], owner["allocations"]["p01-dev-v3"])
        self.assertEqual(owner["allocations"]["p01-dev-v4"]["case_ids"], order)
        self.assertEqual(ex.AUTHORIZATION, ".planning/llm-live-readiness/phases/079-p01-core-dev-candidate-v4/AUTHORIZATION.json")
        self.assertEqual(ex.AUTHORIZATION_IDS["p01-dev-v4"], "p01-core-dev-candidate-079-v1")
        self.assertIn(ex.AUTHORIZATION, ex.guard_file_set(ROOT, ROOT.parents[1]))


class FactCandidateTests(unittest.TestCase):
    def test_v5_has_the_same_cases_under_its_own_authorization(self) -> None:
        ex.use_campaign("p01-dev-v5")
        self.addCleanup(ex.use_campaign, ex.DEV_CAMPAIGN)
        order = [c["case_id"] for c in ex.ordered_cases(CASES)]
        owner = json.loads((ROOT / "evals/live-execution.json").read_text(encoding="utf-8"))
        self.assertIn("p01-dev-v5", owner["approved_campaigns"])
        self.assertEqual(owner["allocations"]["p01-dev-v5"], owner["allocations"]["p01-dev-v4"])
        self.assertEqual(owner["allocations"]["p01-dev-v5"]["case_ids"], order)
        self.assertEqual(ex.AUTHORIZATION, ".planning/llm-live-readiness/phases/080-p01-core-dev-candidate-v5/AUTHORIZATION.json")
        self.assertEqual(ex.AUTHORIZATION_IDS["p01-dev-v5"], "p01-core-dev-candidate-080-v1")
        self.assertIn(ex.AUTHORIZATION, ex.guard_file_set(ROOT, ROOT.parents[1]))

    def test_the_prompt_answers_from_the_records_and_drops_the_meaningless_question(self) -> None:
        classifier, responder = system_prompt("classifier"), system_prompt("responder")
        self.assertIn("other: returns", classifier)
        self.assertIn('"Escalate to a human: ', classifier)
        self.assertIn("Record: give its values", responder)
        for situation in ("exclude each other", "Endless repeat", "not found: say which", "No number given: ask"):
            self.assertIn(situation, responder)
        self.assertNotIn("step failed", (ROOT / "agent/prompts/live-core.md").read_text(encoding="utf-8"))
        self.assertIn("kb_context", system_prompt("kb_researcher"))
        self.assertIn("billing_context", system_prompt("billing_agent"))

    def test_the_observation_says_which_required_fact_is_missing_without_text(self) -> None:
        case = next(c for c in CASES if c["case_id"] == "p01-live-037")
        decision = SimpleNamespace(response="", reason="Threat reported", category="other", action="escalate")
        trace = [SimpleNamespace(agent="classifier", detail="Threat reported")]
        outcome = Outcome(result=SimpleNamespace(decision=decision, trace=trace, stop_reason="escalated"))
        observed = observe(case, outcome)
        self.assertEqual(observed["fact_groups"], [True, False])
        self.assertIs(observed["facts_present"], False)
        self.assertEqual(grade(case, observed), ["facts_missing"])
        self.assertIsNone(observe(case, Outcome(failure="worker_contract"))["fact_groups"])


if __name__ == "__main__":
    unittest.main()
