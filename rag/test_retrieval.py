import json
import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from rag.corpus import SOURCE, ingest, passages
from rag.retrieval import assist
from rag.semantic import verify_files


class CorpusTests(unittest.TestCase):
    def test_source_bounds(self):
        doc = json.loads(SOURCE.read_text())[0]
        for obj in (
            [doc] * 33,
            [],
            [dict(doc, text="x" * 4001)],
            [dict(doc, url="https://cwe.mitre.org.another.example/")],
            [dict(doc, url="http://cwe.mitre.org/")],
            [dict(doc, url="https://x@cwe.mitre.org/test")],
        ):
            with self.subTest(obj=str(obj)[:80]), self.assertRaises(ValueError):
                ingest(json.dumps(obj).encode())
        with self.assertRaises(ValueError):
            ingest(b" " * 65537)

    def test_chunk_overlap_preserves_source(self):
        doc = json.loads(SOURCE.read_text())[0]
        doc["text"] = " ".join(f"word{i}" for i in range(170))
        chunks = ingest(json.dumps([doc]).encode())
        self.assertEqual(len(chunks), 3)
        self.assertTrue(all(c.url == doc["url"] for c in chunks))
        self.assertEqual(chunks[1].text.split()[0], "word68")
        self.assertEqual(chunks[-1].text.split()[-1], "word169")

    def test_lexical_extract_and_abstain(self):
        with patch.dict(os.environ, {"SENTINEL_RAG_MODE": "lexical"}):
            hit = assist("How does measured boot provide attestation evidence?")
            self.assertEqual(hit["citations"][0]["title"], "MCUboot design · Measured boot")
            self.assertIn(
                (hit["answer"], hit["citations"][0]["url"]), [(p.text, p.url) for p in passages()]
            )
            self.assertEqual(assist("What is the best recipe for marmalade?")["citations"], [])
            with self.assertRaises(ValueError):
                assist("x" + " " * 1500)

    def test_model_missing_and_fallback(self):
        with TemporaryDirectory() as temp:
            with self.assertRaises(ValueError):
                verify_files(Path(temp))
            with patch.dict(
                os.environ, {"SENTINEL_RAG_MODE": "semantic", "SENTINEL_RAG_MODEL_DIR": temp}
            ):
                result = assist("How does measured boot work?")
                self.assertIn("fallback", result["mode"])
                self.assertTrue(result["citations"])

    @unittest.skipUnless(
        os.getenv("SENTINEL_RAG_MODE") == "semantic", "Requires installed local model"
    )
    def test_real_offline_semantic_citation(self):
        with patch(
            "socket.socket.connect", side_effect=AssertionError("Unexpected network request")
        ):
            result = assist("What happens after an unconfirmed trial firmware update?")
            self.assertEqual(result["mode"], "Local Sentence Transformers + FAISS")
            citation = result["citations"][0]
            self.assertEqual(citation["title"], "MCUboot design · Upgrade and revert")
            self.assertIn(
                (result["answer"], citation["url"]), [(p.text, p.url) for p in passages()]
            )
