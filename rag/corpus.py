"""Validate the fixed editorial corpus and preserve a source for every retrieval passage."""

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit

SOURCE = Path(__file__).with_name("guidance.json")
HOSTS = frozenset(
    {
        "cwe.mitre.org",
        "docs.mcuboot.com",
        "www.first.org",
        "www.sei.cmu.edu",
        "cheatsheetseries.owasp.org",
        "docs.zephyrproject.org",
        "nvd.nist.gov",
    }
)


@dataclass(frozen=True)
class Passage:
    title: str
    url: str
    keywords: str
    text: str

    @property
    def searchable(self):
        return f"{self.title}. {self.keywords}. {self.text}"


def ingest(raw):
    if len(raw) > 65_536:
        raise ValueError("Corpus exceeds 64 KiB")
    docs = json.loads(raw)
    if not isinstance(docs, list) or not 1 <= len(docs) <= 32:
        raise ValueError("Expected 1–32 curated source records")
    out = []
    for doc in docs:
        if not isinstance(doc, dict) or set(doc) != {"title", "url", "keywords", "text"}:
            raise ValueError("Invalid source record fields")
        for name, limit in (("title", 140), ("url", 500), ("keywords", 500), ("text", 4000)):
            if not isinstance(doc[name], str) or not 1 <= len(doc[name].strip()) <= limit:
                raise ValueError("Invalid source record size")
        link = urlsplit(doc["url"])
        if link.scheme != "https" or link.netloc not in HOSTS:
            raise ValueError("Source URL must use an approved documentation host")
        words = doc["text"].split()
        for start in range(0, len(words), 68):
            out.append(
                Passage(
                    doc["title"], doc["url"], doc["keywords"], " ".join(words[start : start + 80])
                )
            )
            if start + 80 >= len(words):
                break
    return tuple(out)


@lru_cache(maxsize=1)
def passages():
    with SOURCE.open("rb") as handle:
        return ingest(handle.read(65_537))
