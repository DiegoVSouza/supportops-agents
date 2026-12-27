"""The sealed holdout path, exercised with development tickets. The real sealed files are never read here."""
from __future__ import annotations

import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import campaign_execution as ex
from scripts import diagnostic_review as review
from scripts import run_live_campaign as cli
from scripts import sealed_holdout as sealed

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "evals/datasets/records-dev-v7"
REFERENCES = ROOT / "evals/graders/task-grader-v1/oracle-records-dev-v7.jsonl"


class SealedHoldoutTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(ex.use_campaign, ex.DEV_CAMPAIGN)
        self.base = Path(temp.name)
        self.folder = self.base / "sealed"
        self.folder.mkdir()
        rename = lambda text: text.replace("p01-rc7-", "p01-h2-").replace('"split": "development"', '"split": "holdout"')  # noqa: E731
        for source, name in ((DATA / "cases.jsonl", "cases.jsonl"), (DATA / "records.json", "records.json"), (REFERENCES, "references.jsonl")):
            (self.folder / name).write_text(rename(source.read_text(encoding="utf-8")), encoding="utf-8", newline="\n")
        self.seal = self.base / "seal.json"
        self.seal.write_text(json.dumps({"sha256": sealed.hashes(self.folder)}), encoding="utf-8")

    def test_only_the_sealed_bytes_load(self) -> None:
        cases, _ = sealed.load_sealed(self.folder, self.seal)
        self.assertEqual({c["split"] for c in cases}, {"holdout"})
        path = self.folder / "references.jsonl"
        path.write_text(path.read_text(encoding="utf-8") + "\n", encoding="utf-8")
        with self.assertRaisesRegex(sealed.SealBroken, "sealed_files_changed"):
            sealed.load_sealed(self.folder, self.seal)
        with self.assertRaisesRegex(sealed.SealBroken, "seal_unavailable"):
            sealed.load_sealed(self.folder, self.base / "none.json")

    def test_the_folder_must_exist_outside_the_lab(self) -> None:
        for value in ("", str(self.base / "none"), str(DATA)):
            with patch.dict(os.environ, {sealed.FOLDER_VARIABLE: value}), self.assertRaisesRegex(sealed.SealBroken, "sealed_folder_unavailable"):
                sealed.sealed_folder()

    def test_the_check_prints_counts_only_and_refuses_an_incomplete_set(self) -> None:
        with contextlib.redirect_stdout(io.StringIO()) as shown:
            self.assertEqual(sealed.main(["check", "--folder", str(self.folder)]), 1)
        self.assertEqual(json.loads(shown.getvalue()), {"status": "invalid", "problems": 1, "grader": ex.task_grader.GRADER})

    def test_the_command_runs_the_sealed_fixture_with_the_gate_and_a_review_sheet(self) -> None:
        out = self.base / "p01-holdout-v2"
        base = ["--stage", "holdout", "--campaign", "p01-holdout-v2", "--max-trials", "42"]
        with patch.dict(os.environ, {sealed.FOLDER_VARIABLE: str(self.folder), "LLM_MODE": "fake"}), \
                patch.object(sealed.load_sealed, "__defaults__", (self.seal,)), contextlib.redirect_stdout(io.StringIO()) as shown:
            self.assertEqual(cli.main([*base, "--execute-fixture", "--output-dir", str(out)]), 0, shown.getvalue())
            self.assertEqual(cli.main([*base, "--execute-free"]), 2)
            self.assertEqual(review.main(["sheet", "--run-dir", str(out)]), 0)
        self.assertIn("explicit_live_mode_required", shown.getvalue())
        report = json.loads((out / "report.json").read_text(encoding="utf-8"))
        self.assertEqual((report["split"], report["live_model"]["passed"], report["quality_gate"]["criteria"]["critical_failures"]["count"]), ("holdout", 24, 0))
        sheet = (out / "review.md").read_text(encoding="utf-8")
        self.assertEqual(len(review.read_marks(sheet.replace(review.MARK, review.MARK + " boa"))), 24)

    def test_allocation_and_frozen_files_name_the_seal_and_never_the_cases(self) -> None:
        ex.use_campaign(ex.HOLDOUT2_CAMPAIGN)
        owner = json.loads((ROOT / "evals/live-execution.json").read_text(encoding="utf-8"))
        self.assertEqual(owner["allocations"]["p01-holdout-v2"], {"stage": "holdout", "case_ids": sealed.CASE_IDS, "trials_per_case": 1, "max_trials": 42})
        frozen = [name for name in ex.guard_file_set(ROOT, ROOT.parents[1]) if "holdout" in name]
        self.assertEqual(sorted(frozen), [ex.HOLDOUT2_AUTHORIZATION, "projects/p01/evals/datasets/holdout-v2/seal.json"])
        self.assertEqual({p.name for p in (ROOT / "evals/datasets/holdout-v2").glob("*")} - {"seal.json"}, set())


if __name__ == "__main__":
    unittest.main()
