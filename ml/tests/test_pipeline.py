import hashlib
import json
import unittest

from ml.datasets.fixtures import rows
from ml.inference import CHECKPOINT, predict
from ml.preprocessing import tokens
from ml.preprocessing.split import split_rows


class BaselineTests(unittest.TestCase):
    def test_source_contract(self):
        with self.assertRaises(ValueError):
            predict("")
        with self.assertRaises(ValueError):
            predict("x" * 65537)
        p = predict("int f(int *p){return *p;}")
        self.assertIn(p["label"], {"review", "no_signal"})
        self.assertGreaterEqual(p["probability"], 0)
        self.assertLessEqual(p["probability"], 1)

    def test_model_report_identity(self):
        result = json.loads((CHECKPOINT.parents[1] / "evaluation/results.json").read_text())
        self.assertEqual(
            hashlib.sha256(CHECKPOINT.read_bytes()).hexdigest(), result["checkpoint_sha256"]
        )

    def test_split_disjoint_and_reproducible(self):
        original = list(rows())
        first, dropped = split_rows(original)
        second, _ = split_rows(reversed(original))
        self.assertEqual(first, second)
        self.assertGreaterEqual(dropped, 0)
        groups = set()
        unique = set()
        for part in first.values():
            self.assertEqual({0, 1}, {r["label"] for r in part})
            part_groups = {r["project"] for r in part}
            self.assertFalse(groups & part_groups)
            groups.update(part_groups)
            for r in part:
                seq = tuple(tokens(r["code"]))
                self.assertNotIn(seq, unique)
                unique.add(seq)

    def test_duplicate_labels(self):
        original = list(rows())
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            split_rows(original + [dict(original[0], label=0)])

    def test_label_identifiers_excluded(self):
        self.assertEqual(
            tokens("int CWE_bad(){/* FLAW */return 1;}"), tokens("int good(){return 1;}")
        )
