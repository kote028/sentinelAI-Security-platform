"""Read-only review of authorized local source files and ZIP members."""

import argparse
import hashlib
import json
import stat
import zipfile
from pathlib import Path, PurePosixPath
from ml.inference import predict
from security.static_analysis.engine import RULES

EXTENSIONS = {".c", ".h", ".cpp", ".hpp", ".cc", ".cxx"}
MAX_FILE = 65536
MAX_TOTAL = 2 * 1024 * 1024


def review(name, raw):
    text = raw.decode("utf-8")
    if not text.strip() or "\x00" in text:
        raise ValueError("Expected nonempty UTF-8 source")
    findings = []
    for line_number, line in enumerate(text.splitlines(), 1):
        for pattern, title, severity, cwe, remediation in RULES:
            if pattern.search(line):
                findings.append(
                    {
                        "line": line_number,
                        "title": title,
                        "severity": severity,
                        "cwe": cwe,
                        "remediation": remediation,
                        "origin": "SentinelAI rules",
                        "verification": "suspected",
                    }
                )
    return {
        "file": name,
        "sha256": hashlib.sha256(raw).hexdigest(),
        "findings": findings,
        "prediction": predict(text),
    }


def analyze(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_TOTAL:
        raise ValueError("Expected a regular source file or ZIP of at most 2 MiB")
    if path.suffix.lower() in EXTENSIONS and path.stat().st_size <= MAX_FILE:
        return [review(path.name, path.read_bytes())]
    if path.suffix.lower() != ".zip":
        raise ValueError("Unsupported type or oversized translation unit")
    result = []
    seen = set()
    with zipfile.ZipFile(path) as archive:
        members = archive.infolist()
        if len(members) > 128 or sum(x.file_size for x in members) > MAX_TOTAL:
            raise ValueError("Archive exceeds review limits")
        for member in members:
            name = PurePosixPath(member.filename)
            if (
                name.is_absolute()
                or ".." in name.parts
                or "\\" in member.filename
                or ":" in member.filename
                or stat.S_ISLNK(member.external_attr >> 16)
                or member.flag_bits & 1
                or name in seen
            ):
                raise ValueError("Invalid archive member")
            seen.add(name)
            if member.is_dir() or name.suffix.lower() not in EXTENSIONS:
                continue
            if member.file_size > MAX_FILE or member.compress_type not in {
                zipfile.ZIP_STORED,
                zipfile.ZIP_DEFLATED,
            }:
                raise ValueError("Unsupported archive member size or compression")
            with archive.open(member) as stream:
                raw = stream.read(MAX_FILE + 1)
            if len(raw) > MAX_FILE:
                raise ValueError("Expanded source exceeds limit")
            result.append(review(str(name), raw))
    if not result:
        raise ValueError("Archive contains no supported C/C++ source")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(analyze(args.path), indent=2))
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        parser.exit(2, f"Review failed: {exc}\n")
