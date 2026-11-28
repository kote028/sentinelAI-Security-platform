"""Shared classification metrics and JSON reporting."""

import json

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)


def metrics(labels, scores):
    predicted = np.asarray(scores) >= 0.5
    tn, fp, fn, tp = confusion_matrix(labels, predicted, labels=[0, 1]).ravel().tolist()
    return dict(
        accuracy=accuracy_score(labels, predicted),
        precision=precision_score(labels, predicted, zero_division=0),
        recall=recall_score(labels, predicted),
        f1=f1_score(labels, predicted, zero_division=0),
        macro_f1=f1_score(labels, predicted, average="macro", zero_division=0),
        roc_auc=roc_auc_score(labels, scores),
        average_precision=average_precision_score(labels, scores),
        false_positive_rate=fp / (tn + fp),
        confusion_matrix=[[tn, fp], [fn, tp]],
    )


def write(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n")
