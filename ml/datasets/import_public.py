"""Convert original Devign JSON or a Big-Vul function-level CSV to grouped JSONL."""

import argparse
import csv
import json
from pathlib import Path


def convert(source, kind):
    if kind == "devign":
        iterable = json.load(source)
        code_key, label_key = "func", "target"
    else:
        csv.field_size_limit(16 * 1024 * 1024)
        iterable = csv.DictReader(source)
        code_key, label_key = "func_before", "vul"
    for row in iterable:
        group = str(row.get("project") or "").strip()
        if not group:
            raise ValueError("Missing upstream project provenance")
        code = row[code_key]
        if code and code.strip() and len(code) <= 65536:
            label = int(row[label_key])
            if label not in {0, 1}:
                raise ValueError("Expected binary upstream label")
            yield dict(project=group, code=code, label=label)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("kind", choices=["devign", "bigvul"])
    parser.add_argument("source", type=Path)
    args = parser.parse_args()
    with args.source.open(newline="", encoding="utf8") as stream:
        for record in convert(stream, args.kind):
            print(json.dumps(record))


if __name__ == "__main__":
    main()
