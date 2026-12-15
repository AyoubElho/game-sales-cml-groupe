import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.experiments import monitor, run
from src.report_generator import CHARTS, render


class PipelineTests(unittest.TestCase):
    def test_experiment_to_pull_request_report(self):
        spec = {"id": "test-lr", "model": "logistic", "params": {"C": 1.0}}
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            result = run([spec], out)
            stored = json.loads((out / "metrics.json").read_text())
            trace = json.loads((out / "run_metadata.json").read_text())
            self.assertEqual(trace["experiments"], [spec])
            self.assertEqual(len(trace["dataset_sha256"]), 64)
            self.assertEqual(json.loads((out / "monitoring.json").read_text()), stored["monitoring"])
            reference = json.loads(Path("baseline/baseline_metrics.json").read_text())
            self.assertEqual(stored["baseline"], reference)
            self.assertEqual(stored["winner"], spec)
            self.assertEqual(len(stored["candidates"][0]["folds"]), 3)
            self.assertEqual(sum(map(sum, stored["holdout"]["confusion_matrix"])), 1783)
            self.assertIn("f1_relative_pct", (out / "comparison.csv").read_text())
            markdown = (out / "report.md").read_text()
            self.assertIn("test-lr", markdown)
            self.assertIn("C=1.0", markdown)
            hosted = render(result, "https://example.org/repo/blob/revision")
            for name in CHARTS:
                self.assertIn(f"]({name})", markdown)
                self.assertIn(f"/{name}?raw=true)", hosted)
                self.assertTrue((out / name).read_bytes().startswith(b"\x89PNG\r\n\x1a\n"))

    def test_training_failure_produces_no_report(self):
        spec = {"id": "bad", "model": "logistic", "params": {"C": -1}}
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                run([spec], Path(tmp))
            self.assertFalse(Path(tmp, "report.md").exists())

    def test_duplicate_configs_fail_before_training(self):
        with patch("src.experiments.load_data") as loader:
            with self.assertRaises(ValueError):
                run([{"id": "same"}] * 2, Path("unused"))
            loader.assert_not_called()

    def test_monitoring_alerts_on_validation_regression(self):
        rows = [{"id": "baseline", "f1": 0.4}, {"id": "low", "f1": 0.3},
                {"id": "equal", "f1": 0.4}]
        result = monitor(rows)
        self.assertEqual(result["status"], "warning")
        self.assertEqual([a["experiment"] for a in result["alerts"]], ["low"])
