import unittest

from src.evaluate import evaluate
from src.experiments import comparison


class MetricTests(unittest.TestCase):
    def test_scores_and_matrix_orientation(self):
        scores = evaluate([0, 0, 1, 1, 1], [0, 1, 0, 1, 1])
        self.assertEqual(scores["confusion_matrix"], [[1, 1], [1, 2]])
        self.assertEqual(scores["accuracy"], 0.6)
        for key in ("precision", "recall", "f1"):
            self.assertAlmostEqual(scores[key], 2 / 3)
        self.assertEqual(scores["classification_report"]["million_seller"]["support"], 3)

    def test_zero_baseline_and_degradation(self):
        baseline = evaluate([0, 1], [0, 0])
        better = evaluate([0, 1], [0, 1])
        row = comparison("winner", [better], [baseline])
        self.assertIsNone(row["f1_relative_pct"])
        self.assertEqual(row["f1_delta"], 1)
        self.assertEqual(row["accuracy_relative_pct"], 100)
        self.assertEqual(comparison("worse", [baseline], [better])["outcome"], "degraded")
