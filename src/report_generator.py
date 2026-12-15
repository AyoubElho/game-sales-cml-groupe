"""Build the same Markdown locally and for CML using only the standard library."""
import re

METRIC_NAMES = ("accuracy", "precision", "recall", "f1")
CHARTS = {
    "performance_comparison.png": "Accuracy, precision, recall and F1 by configuration",
    "f1_comparison.png": "Mean positive-class F1 by configuration",
    "hyperparameters.png": "Hyperparameters and F1 in each validation period",
    "confusion_matrix.png": "Held-out confusion matrix for the selected model",
}


def token(value):
    # Limit configuration values to text safe for a GitHub Markdown code span.
    text = str(value)
    if not re.fullmatch(r"[A-Za-z0-9_.+ -]{1,80}", text):
        raise ValueError("Invalid model or hyperparameter label")
    return text


def settings(spec):
    return ", ".join(f"{token(k)}={token(v)}" for k, v in spec["params"].items())


def change(value):
    return "improved" if value > 0 else "degraded" if value < 0 else "unchanged"


def delta(row, metric):
    relative = row[f"{metric}_relative_pct"]
    display = "n/a" if relative is None else f"{relative:+.1f}%"
    return f"{row[f'{metric}_delta']:+.3f} ({display})"


def values(row):
    return " | ".join(f"{row[key]:.3f}" for key in METRIC_NAMES)


def render(result, image_root=""):
    data, winner = result["dataset"], result["winner"]
    base, score = result["baseline"]["holdout"], result["holdout"]
    compared = result["holdout_comparison"]
    winner_name = token(winner["id"])
    configs = {c["id"]: f"{token(c['model'])} · {settings(c)}" for c in result["candidates"]}
    lines = [
        "# Machine Learning Experiment Report", "",
        f"**{winner_name}** led {len(configs)} candidates on mean validation F1. "
        f"It scored **{score['f1']:.3f} F1** on the final holdout (baseline **{base['f1']:.3f}**).",
        "", "## Dataset", "",
        f"Video Games Sales · {data['raw_rows']:,d} source rows · {data['samples']:,d} eligible releases. "
        f"The four release-time features are platform, genre, publisher and year. "
        f"A positive label means at least one million recorded global unit sales.",
        "", f"The final fit uses {data['train']:,d} releases through {data['last_train_year']:d}. "
        f"The holdout covers {data['last_train_year']+1:d}–{data['last_test_year']:d} "
        f"({data['test']:,d} releases, {data['test_hits']:,d} million-sellers).",
        "", "## Validation results", "",
        "Each score is the mean of three forward-in-time validation periods. "
        "The reference is balanced logistic regression using genre alone.",
        "", "| Experiment | Configuration | Accuracy | Precision | Recall | F1 |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for row in result["validation_comparison"]:
        name = token(row["id"])
        config = configs.get(name, "genre-only logistic")
        lines.append(f"| {name} | `{config}` | {values(row)} |")
    lines += ["", "### Change from baseline", "",
              "Cells give the signed score difference and relative change. "
              "Relative change is undefined when the baseline metric is zero.", "",
              "| Experiment | Δ accuracy | Δ precision | Δ recall | Δ F1 | F1 outcome |",
              "|---|---:|---:|---:|---:|---|"]
    for row in result["validation_comparison"][1:]:
        differences = " | ".join(delta(row, key) for key in METRIC_NAMES)
        lines.append(f"| {token(row['id'])} | {differences} | {change(row['f1_delta'])} |")
    monitoring = result.get("monitoring")
    if monitoring:
        lines += ["", "## Monitoring", "",
                  f"Status: **{monitoring['status']}**. "
                  f"Mean validation F1 baseline: {monitoring['baseline_validation_f1']:.3f}."]
        for alert in monitoring["alerts"]:
            lines.append(f"- {token(alert['experiment'])}: validation F1 {alert['value']:.3f} "
                         f"is below baseline {alert['threshold']:.3f}.")
    lines += ["", "## Best experiment on the holdout", "",
              f"**{winner_name}** · `{token(winner['model'])}` · `{settings(winner)}`. "
              "All candidates use balanced class weights and seed 42.", "",
              "| Model | Accuracy | Precision | Recall | F1 |", "|---|---:|---:|---:|---:|",
              f"| Genre baseline | {values(base)} |", f"| {winner_name} | {values(score)} |",
              "| Change | " + " | ".join(delta(compared, key) for key in METRIC_NAMES) + " |",
              "", "## Visualizations", ""]
    for filename, label in CHARTS.items():
        url = f"{image_root}/{filename}?raw=true" if image_root else filename
        lines += [f"![{label}]({url})", ""]
    _, fp = score["confusion_matrix"][0]
    fn, tp = score["confusion_matrix"][1]
    lines += ["## Conclusion", "",
              f"Held-out F1 changed by {delta(compared, 'f1')} relative to the genre baseline. "
              f"The selected model identified {tp:,d} million-sellers, "
              f"missed {fn:,d}, and flagged {fp:,d} lower-selling releases. "
              "These estimates describe releases captured in this historical catalogue.", ""]
    return "\n".join(lines)
