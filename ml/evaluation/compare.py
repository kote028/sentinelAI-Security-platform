"""Plot measured held-out metrics and optimization curves for trained models."""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent


def main():
    baselines = json.loads((ROOT / "results.json").read_text())
    bert = json.loads((ROOT / "codebert.json").read_text())
    if baselines["dataset_sha256"] != bert["dataset_sha256"]:
        raise ValueError("Reports describe different datasets")
    sizes = {k: v["n"] for k, v in baselines["splits"].items()}
    if sizes != bert["fold_sizes"] or baselines["seed"] != bert["seed"]:
        raise ValueError("Reports use different splits")
    results = [baselines["models"]["tfidf_logistic"], baselines["models"]["xgboost"], bert["test"]]
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.6), layout="constrained")
    for i, (name, result) in enumerate(zip(["Logistic", "XGBoost", "CodeBERT"], results)):
        axes[0].bar(
            np.arange(3) + i * 0.26,
            [result[k] for k in ("f1", "macro_f1", "average_precision")],
            width=0.26,
            label=name,
        )
    axes[0].set(
        xticks=np.arange(3) + 0.26,
        xticklabels=["F1", "Macro F1", "Avg precision"],
        ylim=(0, 1.08),
        title=f"Held-out fixture families ({sizes['test']} functions)",
    )
    axes[0].legend(fontsize=8)
    epochs = [r["epoch"] for r in bert["history"]]
    for name, key in [("Training", "train_loss"), ("Validation", "validation_loss")]:
        axes[1].plot(epochs, [r[key] for r in bert["history"]], marker="o", label=name)
    axes[1].set(
        xlabel="Fine-tuning epoch",
        xticks=epochs,
        ylabel="Cross-entropy loss",
        title="CodeBERT learning curve",
    )
    axes[1].legend()
    fig.savefig(ROOT / "all-models.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    main()
