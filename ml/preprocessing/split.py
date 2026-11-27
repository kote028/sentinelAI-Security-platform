"""Deduplicate first, then assign complete projects to deterministic folds."""

import hashlib
import random
from collections import defaultdict

from ml.preprocessing import tokens


def split_rows(rows, seed=41):
    seen = {}
    retained = []
    candidates = defaultdict(list)
    grams_by_idx = []
    drops = 0
    for row in sorted(rows, key=lambda r: (r["project"], r["code"])):
        if not row["project"] or type(row["label"]) is not int or row["label"] not in {0, 1}:
            raise ValueError("Each function needs a project identifier and a binary integer label.")
        if not row["code"].strip() or len(row["code"]) > 65536:
            raise ValueError("Invalid function length")
        seq = tokens(row["code"])
        digest = hashlib.sha256("\0".join(seq).encode()).hexdigest()
        if digest in seen:
            if seen[digest] != row["label"]:
                raise ValueError("Conflicting exact duplicate labels")
            drops += 1
            continue
        seen[digest] = row["label"]
        grams = {tuple(seq[i : i + 5]) for i in range(len(seq) - 4)}
        neighbors = {idx for gram in grams for idx in candidates[gram]}
        if any(
            len(grams & grams_by_idx[i]) / len(grams | grams_by_idx[i]) >= 0.90 for i in neighbors
        ):
            drops += 1
            continue
        for gram in grams:
            candidates[gram].append(len(retained))
        retained.append(row)
        grams_by_idx.append(grams)
    projects = sorted({r["project"] for r in retained})
    if len(projects) < 5:
        raise ValueError("Supply at least five independent groups for three folds")
    random.Random(seed).shuffle(projects)
    count = max(1, round(len(projects) * 0.2))
    folds = dict(
        test=set(projects[:count]),
        validation=set(projects[count : 2 * count]),
        train=set(projects[2 * count :]),
    )
    parts = {
        name: [r for r in retained if r["project"] in groups] for name, groups in folds.items()
    }
    for name, part in parts.items():
        if {r["label"] for r in part} != {0, 1}:
            raise ValueError(f"{name} fold lacks both labels")
    return parts, drops
