"""Run the upstream Zephyr two-key MCUboot QEMU lab in an existing west workspace."""

import json
import os
import subprocess
import tempfile
from pathlib import Path


def run():
    root = os.environ.get("ZEPHYR_BASE")
    if not root:
        raise SystemExit("Set ZEPHYR_BASE to a configured local Zephyr checkout.")
    zephyr = Path(root).resolve()
    suite = zephyr / "tests/boot/mcuboot_multiple_keys"
    if not (suite / "pytest/test_multiple_keys.py").is_file():
        raise SystemExit("The Zephyr checkout must contain tests/boot/mcuboot_multiple_keys.")
    out = Path(tempfile.mkdtemp(prefix="sentinel-qemu-"))
    print(f"QEMU build, test results and boot logs: {out}", flush=True)
    result = subprocess.run(
        [
            str(zephyr / "scripts/twister"),
            "-T",
            str(suite),
            "-p",
            "mps2/an385",
            "--outdir",
            str(out),
            "-j",
            "2",
            "--inline-logs",
        ],
        cwd=zephyr,
        timeout=1800,
        check=False,
    )
    if result.returncode:
        raise SystemExit(f"Twister failed. See {out}/twister.log")
    suites = json.loads((out / "twister.json").read_text())["testsuites"]
    passed = {s["name"] for s in suites if s.get("status") == "passed"}
    required = {"bootloader.mcuboot.multiple_keys.key0", "bootloader.mcuboot.multiple_keys.key1"}
    if not required.issubset(passed):
        raise SystemExit("The test report does not record both runtime cases as passed.")
    print("Both signing keys verified under QEMU.")


if __name__ == "__main__":
    run()
