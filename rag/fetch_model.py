"""Operator-only download of the fixed research model; inference never invokes this CLI."""

import argparse
import hashlib
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import urlopen

from rag.semantic import MANIFEST, verify_files


def fetch(destination):
    metadata = json.loads(MANIFEST.read_text())
    destination = destination.resolve()
    base = f"https://huggingface.co/{metadata['repository']}/resolve/{metadata['revision']}/"
    for name, expected in metadata["files"].items():
        path = destination / name
        if path.exists():
            with path.open("rb") as source:
                digest = hashlib.sha256()
                for block in iter(lambda: source.read(1 << 20), b""):
                    digest.update(block)
            if digest.hexdigest() != expected["sha256"]:
                raise ValueError(f"Existing model file differs: {name}")
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = None
        try:
            with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
                temporary = Path(stream.name)
                with urlopen(base + name, timeout=60) as response:
                    digest = hashlib.sha256()
                    total = 0
                    for block in iter(lambda: response.read(1 << 20), b""):
                        total += len(block)
                        if total > expected["bytes"]:
                            raise ValueError(f"Download exceeds expected size: {name}")
                        stream.write(block)
                        digest.update(block)
                if total != expected["bytes"] or digest.hexdigest() != expected["sha256"]:
                    raise ValueError(f"Download differs from the pinned model: {name}")
            temporary.replace(path)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
    verify_files(destination)


if __name__ == "__main__":
    command = argparse.ArgumentParser()
    command.add_argument("destination", type=Path)
    fetch(command.parse_args().destination)
