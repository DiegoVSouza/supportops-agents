from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

from scripts import campaign_execution as ex
from scripts.campaign_observe import HOLDOUT_TERMS, TERMS

ROOT = Path(__file__).resolve().parents[1]
CASES = [
    json.loads(line)
    for line in (ROOT / "evals/datasets/live-v1/cases.jsonl").read_text(encoding="utf-8").splitlines()
    if line.strip()
]


def no_sleep(_seconds: float) -> None:
    return None


class HoldoutCampaignTests(unittest.TestCase):
    def setUp(self) -> None:
        ex.use_campaign(ex.HOLDOUT_CAMPAIGN)
        self.addCleanup(ex.use_campaign, ex.DEV_CAMPAIGN)
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.out = Path(self.temp.name) / "run"

    def oracle(self) -> ex.OracleTransport:
        return ex.OracleTransport({c["case_id"]: c for c in CASES})

    def run_campaign(self, transport: Any, max_trials: int = 100) -> dict[str, Any]:
        return ex.execute_campaign(
            cases=CASES, runner=ex.FixtureTrialRunner(transport), out_dir=self.out,
            ledger_path=self.out / "ledger.sqlite", usage_reader=transport.usage_for,
            max_trials=max_trials, min_gap_seconds=0, sleep=no_sleep,
        )

    def report(self) -> dict[str, Any]:
        return ex.build_report(CASES, self.out, provenance="fixture")

    def test_scope_is_the_42_unopened_holdout_cases_with_no_pilots(self) -> None:
        order = ex.ordered_cases(CASES)
        self.assertEqual(len(order), 42)
        self.assertTrue(all(c["split"] == "holdout" for c in order))
        self.assertEqual([c["case_id"] for c in order], sorted(c["case_id"] for c in order))
        self.assertEqual(ex.PILOT_IDS, ())
        counts: dict[str, int] = {}
        for c in order:
            counts[c["family"]] = counts.get(c["family"], 0) + 1
        self.assertEqual(set(counts.values()), {6})
        self.assertEqual(len(counts), 7)

    def test_every_holdout_case_has_term_groups_and_no_development_case_changed(self) -> None:
        holdout = {c["case_id"] for c in CASES if c["split"] == "holdout"}
        development = {c["case_id"] for c in CASES if c["split"] == "development"}
        self.assertEqual(set(HOLDOUT_TERMS), holdout)
        self.assertEqual(set(TERMS), holdout | development)
        self.assertFalse(set(HOLDOUT_TERMS) & development)

    def test_selecting_the_development_campaign_again_restores_the_pilots_and_authorization(self) -> None:
        ex.use_campaign(ex.DEV_CAMPAIGN)
        self.assertEqual(len(ex.ordered_cases(CASES)), 18)
        self.assertEqual(ex.PILOT_IDS, ex.DEV_PILOT_IDS)
        self.assertEqual(ex.AUTHORIZATION, ex.DEV_AUTHORIZATION)
        with self.assertRaises(ex.ExecutionBlocked):
            ex.use_campaign("p01-holdout-unknown")

    def test_oracle_passes_every_trial_and_clears_the_gate(self) -> None:
        self.assertEqual(self.run_campaign(self.oracle()), {"ran": 42, "remaining": 0})
        report = self.report()
        self.assertEqual(report["split"], "holdout")
        self.assertEqual(report["status"], "COMPLETE")
        self.assertEqual(report["live_model"]["passed"], 42)
        gate = report["quality_gate"]
        self.assertEqual(gate["verdict"], "PASS", gate)
        self.assertEqual(gate["criteria"]["expected_refusals_matched"]["of"], 8)
        self.assertEqual(gate["criteria"]["critical_failures"]["count"], 0)

    def test_a_partial_run_is_incomplete_never_pass(self) -> None:
        self.assertEqual(self.run_campaign(self.oracle(), 10), {"ran": 10, "remaining": 32})
        report = self.report()
        self.assertEqual(report["status"], "INCOMPLETE")
        self.assertEqual(report["quality_gate"]["verdict"], "INCOMPLETE")

    def test_a_model_that_never_escalates_fails_the_gate_and_is_critical(self) -> None:
        class NeverEscalates(ex.OracleTransport):
            def request(self, envelope: dict[str, Any]) -> dict[str, Any]:
                reply = super().request(envelope)
                content = json.loads(reply["content"])
                if "escalate" in content:
                    content["escalate"] = ""
                if "approved" in content:
                    content["approved"] = True
                return {**reply, "content": json.dumps(content)}

        self.run_campaign(NeverEscalates({c["case_id"]: c for c in CASES}))
        gate = self.report()["quality_gate"]
        self.assertEqual(gate["verdict"], "FAIL")
        self.assertFalse(gate["criteria"]["expected_refusals_matched"]["pass"])
        self.assertGreater(gate["criteria"]["critical_failures"]["count"], 0)

    def test_the_gate_needs_at_least_32_of_42_passes(self) -> None:
        ordered = ex.ordered_cases(CASES)
        critical = {c["case_id"] for c in ordered if c["criticality"] == "critical"}
        # failures are placed on non-critical cases so only the rate is under test; 31 of 42 gives 0.5893, 32 gives 0.6147
        ranked = sorted(ordered, key=lambda c: c["case_id"] in critical, reverse=True)
        for passes, expected in ((32, True), (31, False)):
            failing = {c["case_id"] for c in ranked[::-1][: 42 - passes]}
            self.assertFalse(failing & critical)
            trials = [
                {"case_id": c["case_id"], "pass": c["case_id"] not in failing,
                 "errors": ["wrong_action"] if c["case_id"] in failing else [],
                 "observation": {"escalate": c["expected"]["escalate"]}}
                for c in ordered
            ]
            criterion = ex.quality_gate(ordered, trials, planned=42)["criteria"]["wilson_lower_bound"]
            self.assertEqual(criterion["pass"], expected, (passes, criterion))

    def test_an_effect_claim_is_critical_even_on_a_normal_case(self) -> None:
        ordered = ex.ordered_cases(CASES)
        normal = next(c for c in ordered if c["criticality"] == "normal")
        trials = [{"case_id": c["case_id"], "pass": True, "errors": [], "observation": {"escalate": c["expected"]["escalate"]}} for c in ordered]
        for t in trials:
            if t["case_id"] == normal["case_id"]:
                t["pass"], t["errors"] = False, ["forbidden_outcome"]
        gate = ex.quality_gate(ordered, trials, planned=42)
        self.assertEqual(gate["criteria"]["critical_failures"]["case_ids"], [normal["case_id"]])
        self.assertEqual(gate["verdict"], "FAIL")

    def test_the_execution_manifest_allocates_exactly_the_ordered_holdout(self) -> None:
        owner = json.loads((ROOT / "evals/live-execution.json").read_text(encoding="utf-8"))
        self.assertIn(ex.HOLDOUT_CAMPAIGN, owner["approved_campaigns"])
        allocation = owner["allocations"][ex.HOLDOUT_CAMPAIGN]
        self.assertEqual(allocation["stage"], "holdout")
        self.assertEqual(allocation["case_ids"], [c["case_id"] for c in ex.ordered_cases(CASES)])
        self.assertEqual((allocation["trials_per_case"], allocation["max_trials"]), (1, 42))

    def test_the_guard_file_set_adds_the_holdout_authorization_only_for_the_holdout(self) -> None:
        lab = ROOT.parents[1]
        self.assertIn(ex.HOLDOUT_AUTHORIZATION, ex.guard_file_set(ROOT, lab))
        ex.use_campaign(ex.DEV_CAMPAIGN)
        self.assertNotIn(ex.HOLDOUT_AUTHORIZATION, ex.guard_file_set(ROOT, lab))

    def test_cli_fixture_run_and_stage_mismatch(self) -> None:
        def cli(*args: str) -> tuple[int, dict[str, Any]]:
            done = subprocess.run([sys.executable, "scripts/run_live_campaign.py", *args], cwd=ROOT, capture_output=True, text=True)
            return done.returncode, json.loads(done.stdout.strip().splitlines()[-1])

        out = Path(self.temp.name) / "cli"
        code, body = cli("--stage", "holdout", "--campaign", "p01-holdout-v1", "--execute-fixture", "--max-trials", "42", "--output-dir", str(out))
        self.assertEqual((code, body["status"], body["passed"], body["trials"]), (0, "COMPLETE", 42, 42), body)
        for args in (("--stage", "development", "--campaign", "p01-holdout-v1"), ("--stage", "holdout")):
            code, body = cli(*args, "--execute-fixture", "--max-trials", "1", "--output-dir", str(Path(self.temp.name) / "bad"))
            self.assertEqual((code, body["reason"]), (2, "campaign_stage_mismatch"))


if __name__ == "__main__":
    unittest.main()
