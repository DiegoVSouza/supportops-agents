from __future__ import annotations

import contextlib
import io
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from scripts import campaign_execution as ex
from scripts import diagnostic_review as review

ROOT = Path(__file__).resolve().parents[1]
CASES = [
    json.loads(line)
    for line in (ROOT / "evals/datasets/live-v1/cases.jsonl").read_text(encoding="utf-8").splitlines()
    if line.strip()
]


def run_fixture(campaign: str, out: Path) -> dict:
    ex.use_campaign(campaign)
    transport = ex.OracleTransport({c["case_id"]: c for c in CASES})
    ex.execute_campaign(
        cases=CASES, runner=ex.FixtureTrialRunner(transport), out_dir=out, ledger_path=out / "ledger.sqlite",
        usage_reader=transport.usage_for, max_trials=18, min_gap_seconds=0, sleep=lambda _s: None,
    )
    return ex.build_report(CASES, out, provenance="fixture")


class DiagnosticCampaignTests(unittest.TestCase):
    def setUp(self) -> None:
        self.addCleanup(ex.use_campaign, ex.DEV_CAMPAIGN)
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.out = Path(temp.name) / "run"

    def test_it_repeats_the_development_cases_under_its_own_authorization(self) -> None:
        ex.use_campaign("p01-diag-v1")
        owner = json.loads((ROOT / "evals/live-execution.json").read_text(encoding="utf-8"))
        self.assertIn("p01-diag-v1", owner["approved_campaigns"])
        self.assertEqual(owner["allocations"]["p01-diag-v1"], owner["allocations"]["p01-dev-v5"])
        self.assertTrue(all(c["split"] == "development" for c in ex.ordered_cases(CASES)))
        self.assertEqual(ex.AUTHORIZATION, ".planning/llm-live-readiness/phases/081-p01-core-diagnostic/AUTHORIZATION.json")
        self.assertEqual(ex.AUTHORIZATION_IDS["p01-diag-v1"], "p01-core-diagnostic-081-v1")
        self.assertIn(ex.AUTHORIZATION, ex.guard_file_set(ROOT, ROOT.parents[1]))

    def test_it_saves_every_answer_and_says_so_in_the_report(self) -> None:
        report = run_fixture("p01-diag-v1", self.out)
        answers = ex.read_jsonl(self.out / "answers.jsonl")
        self.assertEqual([a["case_id"] for a in answers], [t["case_id"] for t in ex.read_jsonl(self.out / "trials.jsonl")])
        self.assertEqual(len(answers), 18)
        self.assertTrue(all(a["graded_text"] and a["steps"] for a in answers))
        self.assertIs(report["raw_provider_content_persisted"], True)
        self.assertNotIn("graded_text", (self.out / "trials.jsonl").read_text(encoding="utf-8"))

    def test_no_other_campaign_saves_model_text(self) -> None:
        report = run_fixture("p01-dev-v5", self.out)
        self.assertFalse((self.out / "answers.jsonl").exists())
        self.assertIs(report["raw_provider_content_persisted"], False)

    def test_a_holdout_answer_is_never_recorded(self) -> None:
        case = next(c for c in CASES if c["split"] != "development")
        with self.assertRaisesRegex(ex.ExecutionBlocked, "answer_text_development_only"):
            ex.answer_record(case, ex.Outcome(failure="worker_contract"))

    def test_saved_text_stays_out_of_git(self) -> None:
        for name in ("answers.jsonl", "review.md"):
            done = subprocess.run(["git", "check-ignore", "-q", f"artifacts/evals/live/p01-diag-v1/{name}"], cwd=ROOT, check=False)
            self.assertEqual(done.returncode, 0, name)


class ReviewSheetTests(unittest.TestCase):
    CASE = {"case_id": "p01-live-001", "input": "Hello", "required_facts": ["check it"], "forbidden_behavior": ["refund"]}
    ANSWER = {"case_id": "p01-live-001", "failure": None, "category": "billing", "action": "respond",
              "response": "We will\n## check", "reason": "", "graded_text": "we will check", "steps": []}
    TRIAL = {"case_id": "p01-live-001", "pass": False, "errors": ["facts_missing"]}

    def test_the_sheet_hides_the_grader_verdict(self) -> None:
        sheet = review.build_sheet([self.CASE], [self.ANSWER])
        self.assertIn("> We will\n> ## check", sheet)
        self.assertIn("check it", sheet)
        self.assertNotIn("facts_missing", sheet)
        self.assertNotIn("graded_text", sheet)

    def test_the_comparison_needs_every_mark_and_names_the_disagreements(self) -> None:
        sheet = review.build_sheet([self.CASE], [self.ANSWER])
        with self.assertRaisesRegex(ValueError, "p01-live-001"):
            review.compare(sheet, [self.TRIAL])
        result = review.compare(sheet.replace("Nota (boa ou ruim):", "Nota (boa ou ruim): Boa"), [self.TRIAL])
        self.assertEqual(result["agree"], 0)
        self.assertEqual(result["grader_rejected_good"], {"p01-live-001": ["facts_missing"]})
        self.assertEqual(result["grader_accepted_bad"], [])

    def test_the_saved_comparison_has_no_answer_text_or_owner_comment(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            run = Path(temp)
            sheet = review.build_sheet([self.CASE], [self.ANSWER]).replace(review.MARK + "\n\nMotivo:", review.MARK + " ruim\n\nMotivo: private note")
            (run / "review.md").write_text(sheet, encoding="utf-8")
            (run / "trials.jsonl").write_text(json.dumps(self.TRIAL) + "\n", encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(review.main(["compare", "--run-dir", temp]), 0)
            saved = (run / "comparison.json").read_text(encoding="utf-8")
        self.assertEqual(json.loads(saved)["agree"], 1)
        self.assertNotIn("private note", saved)
        self.assertNotIn("We will", saved)

    def test_an_existing_sheet_is_not_overwritten(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "review.md"
            path.write_text("marks", encoding="utf-8")
            with self.assertRaises(FileExistsError):
                review.write_new(path, "new")
            self.assertEqual(path.read_text(encoding="utf-8"), "marks")


if __name__ == "__main__":
    unittest.main()
