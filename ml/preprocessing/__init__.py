"""Feature extraction shared by training and inference."""

import re
from collections import Counter

LEXER = re.compile(
    r'//[^\n]*|/\*[\s\S]*?\*/|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|[A-Za-z_]\w*|\d+\w*|>>|<<|>=|<=|!=|==|&&|\|\||->|[^\s]'
)


def tokens(code):
    # Exclude the function signature to avoid names encoding labels (e.g. Juliet).
    body = code.partition("{")[2] if "{" in code else code
    return [
        ("STR" if t[0] in "\"'" else t)
        for t in LEXER.findall(body)
        if not t.startswith(("//", "/*"))
    ]


def features(code):
    seq = tokens(code)
    return Counter(seq + [a + " " + b for a, b in zip(seq, seq[1:])])
