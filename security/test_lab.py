import hashlib
import json
import unittest
from pathlib import Path
from unittest.mock import patch

from security import lab
from security.vulnerability_intelligence import feed


class LabTests(unittest.TestCase):
    def test_scan_line_evidence(self):
        result = lab.scan("telemetry")
        self.assertTrue(result["findings"])
        for f in result["findings"]:
            self.assertEqual(f["evidence"], result["source"].splitlines()[f["line"] - 1].strip())
            self.assertEqual(f["status"], "suspected")

    def test_clean_control(self):
        result = lab.scan("telemetry-checked")
        self.assertEqual([f for f in result["findings"] if f["origin"] == "SentinelAI rules"], [])

    def test_samples_allowlist(self):
        with self.assertRaises(ValueError):
            lab.scan("../secrets")

    def test_inspection_verified(self):
        item = lab.inspect_binary()
        path = Path(__file__).resolve().parents[1] / "samples" / item["filename"]
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), item["sha256"])
        self.assertIn("protocol_version", item["symbols"])
        self.assertIn(".text", [s["name"] for s in item["sections"]])
        self.assertLessEqual(item["entropy"], 8)

    def test_sbom_matches_evidence(self):
        path = Path(__file__).resolve().parents[1] / "samples/release-tools/package.json"
        component = lab.sbom()["components"][0]
        manifest = json.loads(path.read_bytes())
        self.assertEqual(
            (component["name"], component["version"]), (manifest["name"], manifest["version"])
        )

    def test_recorded_parser_fixture(self):
        report = lab.regressions()
        self.assertTrue(report["passed"])
        self.assertEqual(report["checks"], 256 * 5)
        for name, digest in report["inputs"].items():
            self.assertEqual(
                hashlib.sha256((Path(__file__).parent / "fuzzing" / name).read_bytes()).hexdigest(),
                digest,
            )

    def test_no_source_lookup_by_arbitrary_text(self):
        with self.assertRaises(ValueError):
            lab.intelligence("example firmware 1.2")

    def test_feed_budget_slides_independently(self):
        quota = feed.Budget()
        for _ in range(5):
            self.assertTrue(quota.acquire("NVD", 10))
        self.assertFalse(quota.acquire("NVD", 39))
        self.assertTrue(quota.acquire("EPSS", 39))
        self.assertTrue(quota.acquire("NVD", 40))

    def test_upstream_outage_is_unknown(self):
        with patch.object(feed, "_fetch", return_value=None):
            result = lab.intelligence("CVE-2030-12345")
        self.assertEqual(result["status"], "unavailable")
        self.assertIsNone(result["epss"])
        self.assertIsNone(result["kev"])

    def test_offline_snapshot(self):
        result = lab.intelligence("cve-2022-37434")
        self.assertEqual(result["status"], "found")
        self.assertEqual(len(result["sources"]), 3)
        self.assertIn("snapshot", result["mode"])

    def test_assistant_evidence_and_abstention(self):
        self.assertIn("CWE-134", lab.assist("format string printf")["citations"][0]["title"])
        self.assertEqual(lab.assist("unrelated marmalade")["citations"], [])
        with self.assertRaises(ValueError):
            lab.assist("a" * 1501)
