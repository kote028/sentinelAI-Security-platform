import hashlib
import math
import re
import struct
from collections import Counter
from pathlib import Path

IMAGE = Path(__file__).resolve().parents[2] / "samples/identity.elf"


def inspect_binary():
    data = IMAGE.read_bytes()
    if data[:7] != b"\x7fELF\x02\x01\x01":
        raise ValueError("Expected the bundled little-endian ELF64 object")
    machine = struct.unpack_from("<H", data, 18)[0]
    table = struct.unpack_from("<Q", data, 40)[0]
    stride, count, names_index = struct.unpack_from("<HHH", data, 58)
    sections = [struct.unpack_from("<IIQQQQIIQQ", data, table + i * stride) for i in range(count)]

    def contents(header):
        return data[header[4] : header[4] + header[5]]

    def name_at(names, offset):
        return names[offset:].partition(b"\0")[0].decode("ascii", errors="replace")

    names = contents(sections[names_index])
    labels = [
        {"name": name_at(names, s[0]), "size": s[5], "offset": s[4]} for s in sections if s[0]
    ]
    symbols = []
    for header in sections:
        if header[1] == 2:
            strings = contents(sections[header[6]])
            for offset in range(0, header[5], header[9]):
                name = name_at(strings, struct.unpack_from("<I", data, header[4] + offset)[0])
                if name:
                    symbols.append(name)
    counts = Counter(data)
    entropy = -sum((n / len(data)) * math.log2(n / len(data)) for n in counts.values())
    strings = [s.decode("ascii") for s in re.findall(rb"[ -~]{5,}", data)]
    pattern = re.compile(r"(password\s*=|api[_-]?key\s*=|PRIVATE KEY)", re.I)
    return dict(
        filename=IMAGE.name,
        sha256=hashlib.sha256(data).hexdigest(),
        size=len(data),
        format="ELF64 relocatable object",
        architecture={62: "x86-64", 183: "AArch64"}.get(machine, "unknown"),
        entropy=round(entropy, 4),
        sections=labels,
        symbols=symbols,
        strings=["[redacted indicator]" if pattern.search(s) else s for s in strings],
        secret_indicators=sum(bool(pattern.search(s)) for s in strings),
        scope="Bundled object metadata and heuristic strings inspection",
    )
