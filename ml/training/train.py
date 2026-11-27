"""Train local baselines, export transparent coefficients and record held-out results."""

import argparse
import hashlib
import json
import statistics
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import sklearn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from xgboost import XGBClassifier
from xgboost import __version__ as xgb_version

from ml.evaluation.metrics import metrics, write
from ml.datasets.fixtures import rows
from ml.inference import probability, vector
from ml.preprocessing import features, tokens
from ml.preprocessing.split import split_rows

ROOT = Path(__file__).resolve().parents[1]
SCOPE = "Synthetic C functions; educational review signal, uncalibrated for real projects."


def structural(code):
    seq = tokens(code)
    ops = (
        "if",
        "?",
        "return",
        "<",
        ">",
        ">=",
        "<=",
        "==",
        "!=",
        "&&",
        "||",
        "*",
        "[",
        "/",
        "%",
        "<<",
    )
    return [
        len(seq),
        *(seq.count(op) for op in ops),
        sum(x in {"malloc", "calloc", "realloc"} for x in seq),
        sum(x in {"memcpy", "strcpy", "sprintf", "strlen"} for x in seq),
    ]


def fit(rows_, out, dataset="Original paired C micro-functions", scope=SCOPE):
    parts, dropped = split_rows(rows_)
    x = {k: [r["code"] for r in part] for k, part in parts.items()}
    y = {k: [r["label"] for r in part] for k, part in parts.items()}
    tfidf = TfidfVectorizer(
        analyzer=lambda code: list(features(code).elements()), sublinear_tf=True
    )
    train = tfidf.fit_transform(x["train"])
    lr = LogisticRegression(class_weight="balanced", random_state=41, max_iter=500).fit(
        train, y["train"]
    )
    names = tfidf.get_feature_names_out()
    model = dict(
        name="tfidf-logistic-v1",
        scope=scope,
        bias=lr.intercept_[0],
        threshold=0.5,
        idf=dict(zip(names, tfidf.idf_)),
        weights=dict(zip(names, lr.coef_[0])),
    )
    write(out / "models/baseline.json", model)
    boost = XGBClassifier(
        n_estimators=50,
        max_depth=2,
        n_jobs=1,
        learning_rate=0.08,
        random_state=41,
        eval_metric="logloss",
    )
    sx = {k: np.asarray([structural(c) for c in v]) for k, v in x.items()}
    boost.fit(
        sx["train"],
        y["train"],
        eval_set=[(sx["train"], y["train"]), (sx["validation"], y["validation"])],
        verbose=False,
    )
    boost.save_model(out / "models/xgboost.json")

    def baseline(c):
        return probability(vector(c, model["idf"]), model["weights"], model["bias"])

    def tree(c):
        return float(boost.predict_proba([structural(c)])[0, 1])

    results = {}
    for name, predict_one in [("tfidf_logistic", baseline), ("xgboost", tree)]:
        scores = [predict_one(c) for c in x["test"]]
        if name == "tfidf_logistic":
            np.testing.assert_allclose(
                scores, lr.predict_proba(tfidf.transform(x["test"]))[:, 1], atol=1e-10
            )
        durations = []
        for c in x["test"] * 10:
            start = time.perf_counter_ns()
            predict_one(c)
            durations.append((time.perf_counter_ns() - start) / 1e6)
        results[name] = dict(
            **metrics(y["test"], scores), median_inference_ms=statistics.median(durations)
        )
    report = dict(
        dataset=dataset,
        scope=scope,
        seed=41,
        threshold=0.5,
        duplicates_dropped=dropped,
        versions=dict(sklearn=sklearn.__version__, xgboost=xgb_version, numpy=np.__version__),
        splits={
            k: dict(n=len(y[k]), positives=sum(y[k]), projects=sorted({r["project"] for r in part}))
            for k, part in parts.items()
        },
        models=results,
        checkpoint_sha256=hashlib.sha256((out / "models/baseline.json").read_bytes()).hexdigest(),
        dataset_sha256=hashlib.sha256(json.dumps(rows_, sort_keys=True).encode()).hexdigest(),
    )
    write(out / "evaluation/results.json", report)
    curve = boost.evals_result()
    write(out / "evaluation/xgboost-loss.json", curve)
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.4), layout="constrained")
    for label, key in [("Train", "validation_0"), ("Validation", "validation_1")]:
        axes[0].plot(range(1, 51), curve[key]["logloss"], label=label)
    axes[0].set(xlabel="Boosting round", ylabel="Log loss", title="XGBoost learning curve")
    axes[0].legend()
    for i, (name, result) in enumerate(results.items()):
        axes[1].bar(
            np.arange(3) + i * 0.34,
            [result[k] for k in ("f1", "macro_f1", "average_precision")],
            width=0.34,
            label=name,
        )
    axes[1].set(
        xticks=np.arange(3) + 0.17,
        xticklabels=["F1", "Macro F1", "Avg precision"],
        ylim=(0, 1.05),
        title="Held-out groups",
    )
    axes[1].legend(fontsize=8)
    fig.savefig(out / "evaluation/comparison.png", dpi=160)
    plt.close(fig)
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", type=Path)
    parser.add_argument("--out", type=Path, default=ROOT)
    args = parser.parse_args()
    if args.dataset:
        data = [json.loads(line) for line in args.dataset.read_text().splitlines() if line.strip()]
        result = fit(
            data, args.out, args.dataset.name, "Grouped C/C++ corpus; uncalibrated review signal."
        )
    else:
        result = fit(list(rows()), args.out)
    print(json.dumps(result["models"], indent=2))


if __name__ == "__main__":
    main()
