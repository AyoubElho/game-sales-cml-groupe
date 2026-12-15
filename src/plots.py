import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from sklearn.metrics import ConfusionMatrixDisplay

from .evaluate import METRICS


def save(fig, output, name):
    fig.tight_layout()
    fig.savefig(output / name, dpi=140, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def plot_results(result, output):
    rows = result["validation_comparison"]
    names = [r["id"] for r in rows]
    width = 0.18
    x = np.arange(len(rows))
    fig, ax = plt.subplots(figsize=(8, 4))
    for k, (metric, color) in enumerate(zip(METRICS, ["#23395b", "#258078", "#d3832e", "#79548b"])):
        ax.bar(x + (k - 1.5) * width, [r[metric] for r in rows], width,
               label=metric.capitalize(), color=color)
    ax.set(xticks=x, xticklabels=names, ylim=(0, 1), ylabel="Mean validation score",
           title="Performance across release cohorts")
    ax.legend(ncols=4, loc="upper center")
    save(fig, output, "performance_comparison.png")

    fig, ax = plt.subplots(figsize=(7.5, 3.8))
    values = [r["f1"] for r in rows]
    bars = ax.barh(names, values, color=["#9ca7b2" if n == "baseline" else "#267970" for n in names])
    ax.bar_label(bars, fmt="%.3f", padding=4)
    ax.set(xlim=(0, max(0.1, max(values) * 1.18)), xlabel="Mean positive-class F1",
           title="Million-seller detection on validation cohorts")
    save(fig, output, "f1_comparison.png")

    fig, ax = plt.subplots(figsize=(5, 4))
    ConfusionMatrixDisplay(np.array(result["holdout"]["confusion_matrix"]),
                           display_labels=["Below 1M", "1M+"]).plot(ax=ax, cmap="Blues", colorbar=False)
    ax.set_title(f"{result['winner']['id']} on held-out releases")
    save(fig, output, "confusion_matrix.png")

    fig, ax = plt.subplots(figsize=(9, max(3.5, len(names) * 0.65)))
    configs = result["candidates"]
    labels = [f"{c['model']} · " + ", ".join(f"{k}={v}" for k, v in c["params"].items())
              for c in configs]
    for i, (a, b) in enumerate(result["baseline"]["validation_windows"]):
        ax.scatter([c["folds"][i]["f1"] for c in configs], np.arange(len(configs)),
                   s=55, marker=["o", "s", "^"][i], label=f"{a}–{b}")
    ax.set(yticks=np.arange(len(labels)), yticklabels=labels, xlabel="Positive-class F1",
           title="Hyperparameter sensitivity by validation period")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.2), ncols=3)
    ax.grid(axis="x", alpha=0.2)
    save(fig, output, "hyperparameters.png")
