"""Extract reviewed control-flow variant 01 functions without compiling C sources."""

import argparse
import hashlib
import json
import re
import zipfile
from pathlib import Path

from ml.preprocessing import LEXER

MEMBERS = [
    "C/testcases/CWE484_Omitted_Break_Statement_in_Switch/CWE484_Omitted_Break_Statement_in_Switch__basic_01.c",
    "C/testcases/CWE194_Unexpected_Sign_Extension/s01/CWE194_Unexpected_Sign_Extension__fgets_malloc_01.c",
    "C/testcases/CWE194_Unexpected_Sign_Extension/s01/CWE194_Unexpected_Sign_Extension__fscanf_memcpy_01.c",
    "C/testcases/CWE789_Uncontrolled_Mem_Alloc/s01/CWE789_Uncontrolled_Mem_Alloc__malloc_char_rand_01.c",
    "C/testcases/CWE789_Uncontrolled_Mem_Alloc/s01/CWE789_Uncontrolled_Mem_Alloc__malloc_char_fgets_01.c",
]
ARCHIVE_SHA = "ada9d7e1c323d283446df3f55bdee0d00bda1fed786785fe98764d58688f38eb"
PATTERN = re.compile(r"(?m)^(?:static )?void (\w+)\s*\(\s*(?:void)?\s*\)\s*\{")


def extract(raw, path):
    text = raw.decode("latin-1")
    for match in PATTERN.finditer(text):
        name = match[1]
        if name.endswith("_bad"):
            label = 1
        elif re.fullmatch(r"good(?:[GB]2[GB]\d*|\d+)", name):
            label = 0
        else:
            continue
        depth = 1
        seq = []
        for token in LEXER.finditer(text, match.end()):
            t = token[0]
            if t.startswith(("//", "/*")):
                continue
            depth += (t == "{") - (t == "}")
            if depth == 0:
                break
            seq.append(t)
        if depth:
            raise ValueError("Incomplete function")
        yield dict(
            project="NIST-Juliet-1.3",
            file=path,
            function=name,
            label=label,
            file_sha256=hashlib.sha256(raw).hexdigest(),
            code="void f(void) { " + " ".join(seq) + " }",
        )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    if hashlib.sha256(args.archive.read_bytes()).hexdigest() != ARCHIVE_SHA:
        raise ValueError("Archive checksum differs from NIST SARD")
    with zipfile.ZipFile(args.archive) as z:
        for path in MEMBERS:
            for row in extract(z.read(path), path):
                print(json.dumps(row))


if __name__ == "__main__":
    main()
