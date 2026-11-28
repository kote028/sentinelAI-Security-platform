"""Extractive assistant with local lexical and opt-in semantic retrieval."""

import math
import os
import re
from collections import Counter
from functools import lru_cache

from rag.corpus import passages

STOP = set(
    "a an and as at be can do does for from how i in is it of on or should that the this to what which with why".split()
)


def tokens(text):
    return [t for t in re.findall(r"[a-z0-9]+(?:-[0-9]+)?", text.lower()) if t not in STOP]


@lru_cache(maxsize=1)
def index():
    counts = [Counter(tokens(row.searchable)) for row in passages()]
    total = len(counts)
    frequencies = Counter(t for row in counts for t in row)
    idf = {t: math.log(1 + (total - n + 0.5) / (n + 0.5)) for t, n in frequencies.items()}
    lengths = [sum(row.values()) for row in counts]
    return counts, idf, lengths


def lexical(question):
    counts, idf, lengths = index()
    query = set(tokens(question))
    average = sum(lengths) / len(lengths)
    scores = [
        sum(
            idf[t] * row[t] * 2.2 / (row[t] + 1.2 * (0.25 + 0.75 * length / average))
            for t in query
            if t in row
        )
        for row, length in zip(counts, lengths)
    ]
    top = max(range(len(scores)), key=scores.__getitem__)
    return passages()[top] if scores[top] >= 1.25 else None


def assist(question):
    if not isinstance(question, str) or not question.strip() or len(question) > 1500:
        raise ValueError("Enter a question between 1 and 1500 characters")
    mode = "Local extractive retrieval"
    if os.getenv("SENTINEL_RAG_MODE", "lexical") == "semantic":
        from rag.semantic import local_index

        try:
            row, _ = local_index(os.getenv("SENTINEL_RAG_MODEL_DIR", "")).retrieve(question)
            mode = "Local Sentence Transformers + FAISS"
        except (OSError, ImportError, ValueError, RuntimeError):
            row = lexical(question)
            mode = "Local lexical fallback (semantic index unavailable)"
    else:
        row = lexical(question)
    if row is None:
        return {
            "answer": "The local evidence library has insufficient guidance for this question.",
            "citations": [],
            "mode": mode,
        }
    return {"answer": row.text, "citations": [{"title": row.title, "url": row.url}], "mode": mode}
