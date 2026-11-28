"""Generate and serve a CycloneDX inventory of the bundled release tooling."""

import argparse
import hashlib
import json
import os
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "samples/release-tools"
SNAPSHOT = Path(__file__).with_name("release-tools.cdx.json")


def sbom():
    inventory = json.loads(SNAPSHOT.read_bytes())
    evidence = {p["name"]: p["value"] for p in inventory["metadata"]["properties"]}
    if (
        evidence["sentinel:manifest:sha256"]
        != hashlib.sha256((ROOT / "package.json").read_bytes()).hexdigest()
    ):
        raise RuntimeError("Source manifest changed. Regenerate the Syft inventory.")
    return inventory


def generate():
    raw = (ROOT / "package.json").read_bytes()
    manifest = json.loads(raw)
    result = subprocess.run(
        [
            "syft",
            "scan",
            "dir:.",
            "--select-catalogers",
            "+javascript-package-cataloger",
            "--source-name",
            manifest["name"],
            "--source-version",
            manifest["version"],
            "-o",
            "cyclonedx-json",
        ],
        check=True,
        capture_output=True,
        timeout=60,
        cwd=ROOT,
        env={**os.environ, "SYFT_CHECK_FOR_APP_UPDATE": "false"},
    )
    bom = json.loads(result.stdout)
    if not any(
        c.get("name") == manifest["name"] and c.get("version") == manifest["version"]
        for c in bom.get("components", [])
    ):
        raise ValueError("Syft did not identify the bundled release package")
    bom["metadata"]["properties"] = [
        {"name": "sentinel:scope", "value": "Bundled release-tools package only"},
        {"name": "sentinel:manifest:sha256", "value": hashlib.sha256(raw).hexdigest()},
    ]
    return bom


def tool_inventory():
    """Local joint scan. Grype uses the operator's existing vulnerability database."""
    with tempfile.TemporaryDirectory() as tmp:
        bom = generate()
        path = Path(tmp) / "bom.json"
        path.write_text(json.dumps(bom))
        result = subprocess.run(
            ["grype", f"sbom:{path}", "-o", "json"],
            check=True,
            timeout=90,
            capture_output=True,
            env={
                **os.environ,
                "GRYPE_DB_AUTO_UPDATE": "false",
                "GRYPE_CHECK_FOR_APP_UPDATE": "false",
            },
        )
        return {"sbom": bom, "matches": json.loads(result.stdout)["matches"]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--refresh", action="store_true", help="Regenerate the bundled Syft inventory"
    )
    if parser.parse_args().refresh:
        bom = generate()
        SNAPSHOT.write_text(json.dumps(bom, indent=2) + "\n")
    else:
        print(json.dumps(tool_inventory(), indent=2))
