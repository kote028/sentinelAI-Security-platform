"""Inference from a transparent JSON checkpoint using Python's standard library."""

import json
import math
from functools import lru_cache
from pathlib import Path

from ml.preprocessing import features

CHECKPOINT = Path(__file__).resolve().parents[1] / "models" / "baseline.json"


@lru_cache(maxsize=1)
def checkpoint():
    return json.loads(CHECKPOINT.read_text())


def vector(code, idf):
    weighted = {t: (1 + math.log(n)) * idf[t] for t, n in features(code).items() if t in idf}
    norm = math.sqrt(sum(v * v for v in weighted.values())) or 1
    return {t: v / norm for t, v in weighted.items()}


def probability(vec, weights, bias):
    score = bias + sum(weights.get(k, 0) * v for k, v in vec.items())
    return 1 / (1 + math.exp(-max(-50, min(50, score))))


def predict(code: str) -> dict:
    if not isinstance(code, str) or not code.strip() or len(code) > 65536:
        raise ValueError("Expected 1–65536 characters of C/C++ source")
    model = checkpoint()
    score = probability(vector(code, model["idf"]), model["weights"], model["bias"])
    return {
        "model": model["name"],
        "probability": score,
        "threshold": model["threshold"],
        "label": "review" if score >= model["threshold"] else "no_signal",
        "scope": model["scope"],
    }
