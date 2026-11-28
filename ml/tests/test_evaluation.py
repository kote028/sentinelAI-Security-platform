"""Research-only validation. The public inference environment needs no training dependencies."""

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

from ml.datasets.fixtures import rows
from ml.datasets.juliet import extract


class DatasetTests(unittest.TestCase):
    def test_extract_functions_ignores_strings_and_comments(self):
        source = b'void unit_bad() { /* } */ const char *s="}"; emit(s); }\nstatic void good1() { return; }\nvoid unit_good() {good1();}'
        records = list(extract(source, "test.c"))
        self.assertEqual([r["label"] for r in records], [1, 0])
        self.assertNotIn("/*", records[0]["code"])
        self.assertEqual(records[0]["file_sha256"], records[1]["file_sha256"])


@unittest.skipUnless(
    all(importlib.util.find_spec(p) for p in ("xgboost", "sklearn", "matplotlib")),
    "requires ML training extras",
)
class TrainingTests(unittest.TestCase):
    def test_metrics_retrain_and_parity(self):
        from ml.evaluation.metrics import metrics
        from ml.training.train import fit

        expected = metrics([0, 1, 0, 1], [0.1, 0.8, 0.2, 0.7])
        self.assertEqual(expected["confusion_matrix"], [[2, 0], [0, 2]])
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            a = fit(list(rows()), folder / "one")
            b = fit(list(rows()), folder / "two")
            self.assertEqual(a["checkpoint_sha256"], b["checkpoint_sha256"])
            self.assertEqual(a["models"]["xgboost"]["f1"], b["models"]["xgboost"]["f1"])
            self.assertEqual(
                a["models"],
                json.loads((folder / "one/evaluation/results.json").read_text())["models"],
            )
