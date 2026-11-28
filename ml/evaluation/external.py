"""Evaluate the frozen checkpoint on a disjoint, single-repository Juliet sample."""

import json
from pathlib import Path

from ml.datasets.fixtures import rows
from ml.evaluation.metrics import metrics, write
from ml.inference import predict
from ml.preprocessing import tokens

ROOT = Path(__file__).resolve().parents[1]


def rows_for_transfer(training):
    samples = [
        json.loads(line)
        for line in (ROOT / "datasets/juliet-evaluation.jsonl").read_text().splitlines()
    ]
    seen = {tuple(tokens(row["code"])) for row in training}
    valid = []
    for row in samples:
        seq = tuple(tokens(row["code"]))
        if seq not in seen:
            valid.append(row)
            seen.add(seq)
    return samples, valid


def main():
    samples, valid = rows_for_transfer(rows())
    scores = [predict(row["code"])["probability"] for row in valid]
    report = {
        "dataset": "NIST Juliet 1.3, five baseline C files, independent external sanity check",
        "n": len(valid),
        "positives": sum(row["label"] for row in valid),
        "raw_functions": len(samples),
        "projects": sorted({r["project"] for r in valid}),
        "metrics": metrics([r["label"] for r in valid], scores),
    }
    write(ROOT / "evaluation/juliet.json", report)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
