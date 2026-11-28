"""Stable JSON-returning functions for the restricted demonstration."""

from firmware_lab.secure_boot.lab import boot
from rag.retrieval import assist
from security.binary_analysis.inspect import inspect_binary
from security.fuzzing.record import regressions
from security.sbom.inventory import sbom
from security.static_analysis.engine import samples, scan
from security.vulnerability_intelligence.feed import intelligence

__all__ = [
    "samples",
    "scan",
    "inspect_binary",
    "sbom",
    "intelligence",
    "regressions",
    "boot",
    "assist",
]
