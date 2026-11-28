"""Passive inspection of authorized local images. No image is executed."""

import argparse
import hashlib
import json
import math
import re
from collections import Counter
from pathlib import Path

LIMIT = 8 * 1024 * 1024
CREDENTIAL = re.compile(rb"passw(?:or)?d|api[_-]?key|bearer |private key|token[=:]", re.I)


def hex_payload(data):
    payload = bytearray()
    eof = False
    for line in data.splitlines():
        if not line.strip():
            continue
        if eof or not line.startswith(b":") or len(line) > 521:
            raise ValueError("Invalid Intel HEX record")
        record = bytes.fromhex(line[1:].decode("ascii"))
        if len(record) < 5 or len(record) != record[0] + 5 or sum(record) % 256:
            raise ValueError("Invalid Intel HEX checksum or length")
        kind = record[3]
        if kind == 0:
            payload.extend(record[4:-1])
        elif kind == 1 and record[:3] == b"\x00\x00\x00":
            eof = True
        elif kind not in (2, 3, 4, 5) or record[0] != (2 if kind in (2, 4) else 4):
            raise ValueError("Unsupported Intel HEX record")
    if not eof:
        raise ValueError("Missing Intel HEX terminator")
    return bytes(payload)


def inspect(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError("Expected a regular file")
    with path.open("rb") as file:
        data = file.read(LIMIT + 1)
    if not 0 < len(data) <= LIMIT:
        raise ValueError("Expected 1 byte to 8 MiB")
    kind = "raw image (format unverified)"
    machine = None
    payload = data
    if data[:4] == b"\x7fELF":
        if len(data) < 52 or data[4] not in (1, 2) or data[5] not in (1, 2) or data[6] != 1:
            raise ValueError("Invalid ELF identification")
        kind = "ELF32" if data[4] == 1 else "ELF64"
        if kind == "ELF64" and len(data) < 64:
            raise ValueError("Truncated ELF64 header")
        value = int.from_bytes(data[18:20], "little" if data[5] == 1 else "big")
        machine = {3: "x86", 40: "ARM", 62: "x86-64", 183: "AArch64", 243: "RISC-V"}.get(
            value, f"e_machine {value}"
        )
    elif path.suffix.lower() == ".hex" or data.startswith(b":"):
        kind = "Intel HEX"
        payload = hex_payload(data)
    elif path.suffix.lower() not in {".bin", ".img"}:
        raise ValueError("Expected ELF, HEX, BIN or IMG")
    counts = Counter(payload)
    length = len(payload)
    entropy = -sum((n / length) * math.log2(n / length) for n in counts.values())
    indicators = []
    for match in re.finditer(rb"[ -~]{5,}", payload):
        if CREDENTIAL.search(match.group()):
            indicators.append(
                {"offset": match.start(), "kind": "possible credential", "value": "[redacted]"}
            )
            if len(indicators) == 64:
                break
    return {
        "file": path.name,
        "sha256": hashlib.sha256(data).hexdigest(),
        "format": kind,
        "size": len(data),
        "architecture": machine,
        "payload_entropy_bits_per_byte": round(entropy, 4),
        "indicators": indicators,
        "scope": "First 64 heuristic credential indicators. HEX offsets refer to concatenated data records.",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(inspect(args.image), indent=2))
    except (OSError, ValueError) as exc:
        parser.exit(2, f"Inspection failed: {exc}\n")
