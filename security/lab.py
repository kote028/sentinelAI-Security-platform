"""Stable JSON-returning functions for the restricted demonstration."""
from security.static_analysis.engine import samples, scan
from security.binary_analysis.inspect import inspect_binary
from security.sbom.inventory import sbom
from security.vulnerability_intelligence.feed import intelligence
from security.fuzzing.record import regressions
from firmware_lab.secure_boot.lab import boot
from rag.retrieval import assist

__all__ = ["samples", "scan", "inspect_binary", "sbom", "intelligence",
           "regressions", "boot", "assist"]
