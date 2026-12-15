"""Select candidates on rolling validation, then evaluate the winner on later releases."""
import argparse
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import subprocess

import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression

from .baseline import run_baseline
from .data_loader import DIGEST, FEATURES, LAST_YEAR, TEST_START, VALIDATION_WINDOWS, load_data, partition
from .evaluate import METRICS, fit_evaluate
from .plots import plot_results
from .report_generator import render
from .train import pipeline


def make_model(spec):
    constructors = {"logistic": LogisticRegression, "forest": RandomForestClassifier}
    options = {"class_weight": "balanced", "random_state": 42}
    if spec["model"] == "logistic":
        options.update(max_iter=1000, solver="liblinear")
    else:
        options["n_jobs"] = 1
    return pipeline(constructors[spec["model"]](**options, **spec["params"]))


def comparison(name, scores, reference):
    row = {"id": name}
    for key in METRICS:
        value = sum(fold[key] for fold in scores) / len(scores)
        base = sum(fold[key] for fold in reference) / len(reference)
        delta = value - base
        row.update({key: value, f"{key}_delta": delta,
                    f"{key}_relative_pct": 100 * delta / base if base else None})
    change = row["f1_delta"]
    row["outcome"] = "improved" if change > 0 else "degraded" if change < 0 else "unchanged"
    return row


def run_metadata(specs):
    try:
        commit = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], stderr=subprocess.DEVNULL, text=True
        ).strip()
        dirty = bool(subprocess.check_output(
            ["git", "status", "--porcelain", "--untracked-files=no"],
            stderr=subprocess.DEVNULL, text=True
        ).strip())
    except (OSError, subprocess.CalledProcessError):
        commit = None
        dirty = None
    return {
        "commit": os.environ.get("GITHUB_SHA") or commit,
        "working_tree_dirty": dirty,
        "github_run_id": os.environ.get("GITHUB_RUN_ID"),
        "github_run_attempt": os.environ.get("GITHUB_RUN_ATTEMPT"),
        "image_id": os.environ.get("EXPERIMENT_IMAGE_ID"),
        "dataset_sha256": DIGEST,
        "requirements_sha256": hashlib.sha256(Path("requirements.txt").read_bytes()).hexdigest(),
        "python": platform.python_version(),
        "packages": {name: importlib.metadata.version(name)
                     for name in ("numpy", "pandas", "scikit-learn", "matplotlib")},
        "random_seed": 42,
        "experiments": specs,
        "validation_windows": VALIDATION_WINDOWS,
        "holdout": [TEST_START, LAST_YEAR],
    }


def monitor(rows):
    baseline = rows[0]["f1"]
    alerts = [
        {"experiment": row["id"], "metric": "validation_f1",
         "value": row["f1"], "threshold": baseline,
         "message": "Validation F1 is below the baseline"}
        for row in rows[1:] if row["f1"] < baseline
    ]
    return {"status": "warning" if alerts else "ok",
            "rule": "Each candidate's mean validation F1 should meet the genre baseline",
            "baseline_validation_f1": baseline, "alerts": alerts}


def run(specs, output):
    ids = [s["id"] for s in specs]
    if not ids or len(ids) != len(set(ids)) or "baseline" in ids:
        raise ValueError("Use a nonempty experiment matrix with unique non-baseline IDs")
    frame, audit = load_data()
    baseline = run_baseline(frame)
    reference = baseline["validation"]
    rows = [comparison("baseline", reference, reference)]
    candidates = []
    for spec in specs:
        scores = [fit_evaluate(make_model(spec), *partition(frame, *window))
                  for window in VALIDATION_WINDOWS]
        rows.append(comparison(spec["id"], scores, reference))
        candidates.append({**spec, "folds": scores})
    winner_row = max(rows[1:], key=lambda row: row["f1"])
    winner = next(spec for spec in specs if spec["id"] == winner_row["id"])
    train, test = partition(frame, TEST_START, LAST_YEAR)
    holdout = fit_evaluate(make_model(winner), train, test)
    result = {
        "dataset": {**audit, "samples": len(frame), "features": FEATURES,
                    "train": len(train), "test": len(test), "test_hits": int(test.hit.sum()),
                    "last_train_year": TEST_START - 1, "last_test_year": LAST_YEAR},
        "baseline": baseline, "candidates": candidates, "validation_comparison": rows,
        "winner": winner, "holdout": holdout,
        "holdout_comparison": comparison(winner["id"], [holdout], [baseline["holdout"]]),
        "monitoring": monitor(rows),
    }
    output.mkdir(parents=True, exist_ok=True)
    (output / "run_metadata.json").write_text(json.dumps(run_metadata(specs), indent=2) + "\n")
    (output / "monitoring.json").write_text(json.dumps(result["monitoring"], indent=2) + "\n")
    (output / "metrics.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    pd.DataFrame(rows).to_csv(output / "comparison.csv", index=False)
    plot_results(result, output)
    (output / "report.md").write_text(render(result))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("experiments.json"))
    parser.add_argument("--output", type=Path, default=Path("reports"))
    args = parser.parse_args()
    result = run(json.loads(args.config.read_text()), args.output)
    print(f"Selected {result['winner']['id']}; holdout F1 {result['holdout']['f1']:.4f}")


if __name__ == "__main__":
    main()
