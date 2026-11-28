"""Run fixed research fixtures in the network-disabled research container."""
import json
from pathlib import Path
from firmware_lab.emulator.arm_lab import run
from security.fuzzing.record import record
from security.static_analysis.engine import scan

print(json.dumps(record(Path("/tmp/parser.json")),indent=2))
print(json.dumps(scan("telemetry"),indent=2))
run(Path("/opt/monocypher.tar.gz"),Path("/tmp/emulator"))
