"""Rebuild the checked-in baseline reference."""
import json
from pathlib import Path

from .data_loader import DIGEST, LAST_YEAR, TEST_START, VALIDATION_WINDOWS, load_data, partition
from .evaluate import fit_evaluate
from .train import baseline_model


def run_baseline(frame):
    folds = [fit_evaluate(baseline_model(), *partition(frame, *window))
             for window in VALIDATION_WINDOWS]
    return {
        "dataset_sha256": DIGEST, "model": "Genre-only balanced logistic regression",
        "validation_windows": VALIDATION_WINDOWS, "validation": folds,
        "holdout": fit_evaluate(baseline_model(), *partition(frame, TEST_START, LAST_YEAR)),
    }


if __name__ == "__main__":
    frame, _ = load_data()
    output = Path("baseline/baseline_metrics.json")
    output.write_text(json.dumps(run_baseline(frame), indent=2) + "\n")
    print(output)
