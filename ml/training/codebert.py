"""Optional CPU/GPU fine-tuning of an explicitly supplied local CodeBERT checkpoint."""

import argparse
import hashlib
import json
import random
import time
from pathlib import Path

import numpy as np
import torch
import transformers
from transformers import AutoModelForSequenceClassification, AutoTokenizer

from ml.datasets.fixtures import rows
from ml.evaluation.external import rows_for_transfer
from ml.evaluation.metrics import metrics, write
from ml.preprocessing import tokens
from ml.preprocessing.split import split_rows


def run(data, checkpoint, out, epochs=3, batch_size=4, max_tokens=256):
    random.seed(41)
    np.random.seed(41)
    torch.manual_seed(41)
    torch.use_deterministic_algorithms(True)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    parts, dropped = split_rows(data)
    tokenizer = AutoTokenizer.from_pretrained(checkpoint, local_files_only=True)
    model = AutoModelForSequenceClassification.from_pretrained(
        checkpoint, local_files_only=True, num_labels=2
    ).to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=2e-5)

    def batches(part):
        for start in range(0, len(part), batch_size):
            batch = part[start : start + batch_size]
            encoded = tokenizer(
                [" ".join(tokens(r["code"])) for r in batch],
                padding=True,
                truncation=True,
                max_length=max_tokens,
                return_tensors="pt",
            ).to(device)
            labels = torch.tensor([r["label"] for r in batch], device=device)
            yield encoded, labels

    def score(part):
        model.eval()
        loss_sum = 0.0
        scores = []
        with torch.inference_mode():
            for inputs, labels in batches(part):
                result = model(**inputs, labels=labels)
                loss_sum += result.loss.item() * len(labels)
                scores.extend(result.logits.softmax(-1)[:, 1].cpu().tolist())
        return loss_sum / len(part), scores

    best = float("inf")
    history = []
    for epoch in range(epochs):
        model.train()
        train = parts["train"].copy()
        random.Random(41 + epoch).shuffle(train)
        total = 0.0
        for inputs, labels in batches(train):
            opt.zero_grad()
            loss = model(**inputs, labels=labels).loss
            total += loss.item() * len(labels)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
        val, _ = score(parts["validation"])
        history.append(
            {"epoch": epoch + 1, "train_loss": total / len(train), "validation_loss": val}
        )
        if val < best:
            best = val
            model.save_pretrained(out / "best", safe_serialization=True)
            tokenizer.save_pretrained(out / "best")
    del opt, model
    model = AutoModelForSequenceClassification.from_pretrained(
        out / "best", local_files_only=True
    ).to(device)
    start = time.perf_counter()
    _, test = score(parts["test"])
    elapsed = time.perf_counter() - start
    result = metrics([r["label"] for r in parts["test"]], test)
    result["batch_inference_ms_per_function"] = 1000 * elapsed / len(test)
    _, transfer_data = rows_for_transfer(data)
    _, transfer_scores = score(transfer_data)
    digest = hashlib.sha256()
    with (out / "best/model.safetensors").open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)
    write(
        out / "results.json",
        dict(
            model="CodeBERT",
            checkpoint=checkpoint.name,
            seed=41,
            device=str(device),
            versions={"torch": str(torch.__version__), "transformers": transformers.__version__},
            training=dict(
                batch_size=batch_size, max_tokens=max_tokens, learning_rate=2e-5, epochs=epochs
            ),
            checkpoint_sha256=digest.hexdigest(),
            dataset_sha256=hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest(),
            transfer=dict(
                n=len(transfer_scores),
                metrics=metrics([r["label"] for r in transfer_data], transfer_scores),
            ),
            duplicates_dropped=dropped,
            test=result,
            history=history,
            fold_sizes={k: len(v) for k, v in parts.items()},
        ),
    )


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--checkpoint", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--dataset", type=Path)
    p.add_argument("--epochs", type=int, default=3)
    args = p.parse_args()
    if args.epochs < 1:
        p.error("epochs must be positive")
    data = (
        list(rows())
        if args.dataset is None
        else [json.loads(line) for line in args.dataset.read_text().splitlines() if line.strip()]
    )
    run(data, args.checkpoint, args.out, args.epochs)


if __name__ == "__main__":
    main()
