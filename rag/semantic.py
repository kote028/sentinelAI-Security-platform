"""Index verified local embeddings in RAM. Requests can only select editorial passages."""

import hashlib
import json
from pathlib import Path
from threading import Lock

from rag.corpus import passages

MANIFEST = Path(__file__).with_name("model.json")
MODEL_LOCK = Lock()
SEMANTIC_THRESHOLD = 0.32
_cached = None


def verify_files(directory):
    metadata = json.loads(MANIFEST.read_text())
    if not directory.is_absolute() or not directory.is_dir():
        raise ValueError("Configure an absolute local model directory")
    for name, expected in metadata["files"].items():
        file = directory / name
        if not file.is_file() or file.stat().st_size != expected["bytes"]:
            raise ValueError("Model file is missing or differs from the pinned revision")
        digest = hashlib.sha256()
        with file.open("rb") as source:
            for block in iter(lambda: source.read(1 << 20), b""):
                digest.update(block)
        if digest.hexdigest() != expected["sha256"]:
            raise ValueError("Model content differs from the pinned revision")
    return metadata


class SemanticIndex:
    def __init__(self, directory):
        verify_files(directory)
        import faiss
        from sentence_transformers import SentenceTransformer

        self.model = SentenceTransformer(
            str(directory),
            device="cpu",
            local_files_only=True,
            trust_remote_code=False,
            model_kwargs={"use_safetensors": True},
        )
        self.rows = passages()
        vectors = self.encode([row.searchable for row in self.rows])
        self.index = faiss.IndexFlatIP(vectors.shape[1])
        self.index.add(vectors)
        self.lock = Lock()

    def encode(self, texts):
        return self.model.encode(
            texts,
            normalize_embeddings=True,
            convert_to_numpy=True,
            batch_size=8,
            show_progress_bar=False,
        ).astype("float32")

    def retrieve(self, question):
        with self.lock:
            scores, ids = self.index.search(self.encode([question]), 1)
        score = float(scores[0, 0])
        return (self.rows[int(ids[0, 0])] if score >= SEMANTIC_THRESHOLD else None), score


def local_index(directory):
    global _cached
    path = Path(directory)
    with MODEL_LOCK:
        if _cached is None or _cached[0] != path:
            _cached = (path, SemanticIndex(path))
        return _cached[1]
