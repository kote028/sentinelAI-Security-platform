"""Measure branch coverage of the bundled C parser under the existing contract."""

import gzip
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "security/fuzzing"


def measure():
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        for name in ("parser", "contract"):
            subprocess.run(
                ["gcc", "-std=c11", "-O0", "--coverage", "-c", TARGET / f"{name}.c"],
                cwd=work,
                check=True,
                timeout=20,
            )
        subprocess.run(
            ["gcc", "--coverage", "parser.o", "contract.o", "-o", "contract"],
            cwd=work,
            check=True,
            timeout=20,
        )
        checks = int(subprocess.check_output([work / "contract"], cwd=work, timeout=5))
        subprocess.run(
            ["gcov", "--branch-probabilities", "--json-format", "parser.gcno"],
            cwd=work,
            check=True,
            capture_output=True,
            timeout=10,
        )
        with gzip.open(work / "parser.gcov.json.gz", "rt") as report:
            (source,) = json.load(report)["files"]
        lines = source["lines"]
        branches = [b for line in lines for b in line["branches"]]
        return {
            "target": "security/fuzzing/parser.c",
            "parser_sha256": hashlib.sha256((TARGET / "parser.c").read_bytes()).hexdigest(),
            "contract_sha256": hashlib.sha256((TARGET / "contract.c").read_bytes()).hexdigest(),
            "gcov": subprocess.check_output(["gcov", "--version"], text=True).splitlines()[0],
            "checks": checks,
            "covered_lines": sum(line["count"] > 0 for line in lines),
            "executable_lines": len(lines),
            "taken_branches": sum(b["count"] > 0 for b in branches),
            "instrumented_branches": len(branches),
        }


if __name__ == "__main__":
    print(json.dumps(measure(), indent=2))
