"""Small extractive retrieval baseline. Corpus is local and read-only."""

import json
import math
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path

STOP = set(
    "a an and as at be can do does for from how i in is it of on or should that the this to what which with why".split()
)


def tokens(text):
    return [t for t in re.findall(r"[a-z0-9]+(?:-[0-9]+)?", text.lower()) if t not in STOP]


@lru_cache(maxsize=1)
def index():
    cards = json.loads(Path(__file__).with_name("guidance.json").read_text())
    counts = [Counter(tokens(c["title"] + " " + c["keywords"] + " " + c["text"])) for c in cards]
    idf = {
        t: math.log(
            1
            + (len(cards) - sum(t in row for row in counts) + 0.5)
            / (sum(t in row for row in counts) + 0.5)
        )
        for row in counts
        for t in row
    }
    return cards, counts, idf


def assist(question):
    if not isinstance(question, str) or not 1 <= len(question.strip()) <= 1500:
        raise ValueError("Enter a question between 1 and 1500 characters")
    cards, counts, idf = index()
    query = set(tokens(question))
    average = sum(row.total() for row in counts) / len(counts)
    scores = [
        sum(
            idf[t] * row[t] * 2.2 / (row[t] + 1.2 * (0.25 + 0.75 * row.total() / average))
            for t in query
            if t in row
        )
        for row in counts
    ]
    top = max(range(len(cards)), key=scores.__getitem__)
    if scores[top] < 1.25:
        return dict(
            answer="The local evidence library has insufficient guidance for this question.",
            citations=[],
            mode="Local extractive retrieval",
        )
    card = cards[top]
    return dict(
        answer=card["text"],
        citations=[{"title": card["title"], "url": card["url"]}],
        mode="Local extractive retrieval",
    )
