import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from firmware_lab.secure_boot import lab


class BootTests(unittest.TestCase):
    def test_decisions_and_slots(self):
        cases = lab.boot()["results"]
        self.assertEqual(len(cases), 7)
        for r in cases:
            with self.subTest(r["scenario"]):
                self.assertTrue(r["passed"])
                self.assertEqual(r["active_slot"], "B" if r["scenario"] == "valid" else "A")
                self.assertTrue(r["log"])

    def test_tampering_fixed_artifact_rejects_even_valid_scenario(self):
        with tempfile.TemporaryDirectory() as work:
            image = Path(work) / "candidate"
            image.write_bytes(b"modified")
            with patch.object(lab, "IMAGE", image):
                result = lab.boot("valid")["results"][0]
            self.assertEqual(result["decision"], "digest mismatch")
            self.assertFalse(result["passed"])

    def test_wrong_key_rejected(self):
        self.assertFalse(lab._verify(lab.HERE / "v3.json", lab.HERE / "other.sig"))

    def test_scenario_allowlist(self):
        with self.assertRaises(ValueError):
            lab.boot("../valid")
