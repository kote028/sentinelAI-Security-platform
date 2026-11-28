"""Regenerate release fixtures with temporary P-256 signing keys."""

import hashlib
import json
import subprocess
import tempfile
from pathlib import Path


def generate():
    here = Path(__file__).resolve().parent
    digest = hashlib.sha256((here.parents[1] / "samples/identity.elf").read_bytes()).hexdigest()
    with tempfile.TemporaryDirectory() as tmp:
        for name in ("release", "other"):
            key = Path(tmp) / name
            subprocess.run(
                [
                    "openssl",
                    "genpkey",
                    "-algorithm",
                    "EC",
                    "-pkeyopt",
                    "ec_paramgen_curve:P-256",
                    "-out",
                    key,
                ],
                check=True,
            )
            if name == "release":
                subprocess.run(
                    ["openssl", "pkey", "-in", key, "-pubout", "-out", here / "public.pem"],
                    check=True,
                )
            for version in (1, 3) if name == "release" else (3,):
                manifest = here / f"v{version}.json"
                manifest.write_text(json.dumps(dict(version=version, sha256=digest)) + "\n")
                signature = here / (f"v{version}.sig" if name == "release" else "other.sig")
                subprocess.run(
                    ["openssl", "dgst", "-sha256", "-sign", key, "-out", signature, manifest],
                    check=True,
                )


if __name__ == "__main__":
    generate()
