"""Run the checked-in retrieval questions against a selected offline retriever."""

import argparse
import hashlib
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

from rag.corpus import SOURCE
from rag.retrieval import assist

QUESTIONS = Path(__file__).with_name("questions.json")


def evaluate():
    rows = []
    questions = json.loads(QUESTIONS.read_text())
    for question, target in questions:
        start = time.perf_counter()
        result = assist(question)
        if (
            os.getenv("SENTINEL_RAG_MODE") == "semantic"
            and result["mode"] != "Local Sentence Transformers + FAISS"
        ):
            raise RuntimeError("Real semantic inference is required for this evaluation")
        actual = result["citations"][0]["title"] if result["citations"] else None
        rows.append(
            {
                "question": question,
                "expected": target,
                "retrieved": actual,
                "correct": actual == target,
                "latency_ms": round((time.perf_counter() - start) * 1000, 3),
            }
        )
    hits = sum(r["correct"] for r in rows if r["expected"])
    correct_rejections = sum(r["correct"] for r in rows if r["expected"] is None)
    return {
        "mode": result["mode"],
        "recorded_at": datetime.now(timezone.utc).isoformat(),
        "corpus_sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
        "questions_sha256": hashlib.sha256(QUESTIONS.read_bytes()).hexdigest(),
        "top1_correct": hits,
        "answerable": sum(r["expected"] is not None for r in rows),
        "correct_abstentions": correct_rejections,
        "unanswerable": sum(r["expected"] is None for r in rows),
        "cases": rows,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    text = json.dumps(evaluate(), ensure_ascii=False, indent=2)
    if args.output:
        args.output.write_text(text + "\n")
    else:
        print(text)
