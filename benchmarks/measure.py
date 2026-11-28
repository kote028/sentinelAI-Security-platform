"""Measure sequential CPU wall time on fixed inputs at the service boundary."""

import hashlib
import json
import platform
import shutil
import statistics
import sys
import time
from datetime import datetime, UTC
from pathlib import Path
from ml.inference import predict
from security import lab


def measure(func, repeats):
    func()
    ms = []
    for _ in range(repeats):
        start = time.perf_counter_ns()
        func()
        ms.append((time.perf_counter_ns() - start) / 1e6)
    return {
        "runs": len(ms),
        "median_ms": round(statistics.median(ms), 4),
        "max_ms": round(max(ms), 4),
    }


def main():
    code = lab.samples()[0]["source"]
    measurements = {
        name: measure(fn, n)
        for name, fn, n in [
            ("static_telemetry", lambda: lab.scan("telemetry"), 20),
            ("baseline_telemetry", lambda: predict(code), 100),
            ("boot_seven_scenarios", lab.boot, 10),
            ("binary_fixture", lab.inspect_binary, 50),
            ("sbom_snapshot", lab.sbom, 50),
        ]
    }
    data = {
        "utc": datetime.now(UTC).isoformat(),
        "machine": platform.machine(),
        "python": sys.version.split()[0],
        "source_sha256": hashlib.sha256(code.encode()).hexdigest(),
        "available_tools": {
            t: bool(shutil.which(t)) for t in ["cppcheck", "semgrep", "clang-tidy", "openssl"]
        },
        "measurements": measurements,
    }
    Path("reports/benchmarks.json").write_text(json.dumps(data, indent=2) + "\n")


if __name__ == "__main__":
    main()
