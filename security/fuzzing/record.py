"""Local-only regression evidence for a fixed, source-controlled C target."""

import hashlib
import json
import subprocess
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).parent.resolve()
REPORT = HERE / "results.json"


def regressions():
    return json.loads(REPORT.read_text())


def record(output=REPORT):
    with tempfile.TemporaryDirectory() as tmp:
        files = [HERE / "parser.c", HERE / "contract.c"]
        binary = Path(tmp) / "contract"
        subprocess.run(
            [
                "gcc",
                "-std=c11",
                "-Wall",
                "-Wextra",
                "-Werror",
                "-O1",
                "-fsanitize=undefined",
                "-fno-sanitize-recover=all",
                *files,
                "-o",
                binary,
            ],
            check=True,
            timeout=20,
        )
        start = time.perf_counter()
        proc = subprocess.run([binary], capture_output=True, check=True, timeout=5)
        duration = time.perf_counter() - start
        result = dict(
            mode="Recorded finite-domain C parser regression",
            checks=int(proc.stdout),
            passed=True,
            duration_ms=round(1000 * duration, 3),
            compiler=subprocess.check_output(["gcc", "--version"], text=True).splitlines()[0],
            instrumentation="UndefinedBehaviorSanitizer",
            recorded_at=datetime.now(timezone.utc).isoformat(),
            inputs={f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in files},
        )
        output.write_text(json.dumps(result, indent=2) + "\n")
        return result


if __name__ == "__main__":
    record()
