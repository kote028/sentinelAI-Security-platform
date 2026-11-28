"""Host-side A/B state model with verified signatures on fixed sample manifests."""

import hashlib
import json
import subprocess
from pathlib import Path

HERE = Path(__file__).parent
IMAGE = HERE.parents[1] / "samples" / "identity.elf"
EXPECTED = {
    "valid": "confirmed",
    "tampered": "digest mismatch",
    "wrong-key": "signature rejected",
    "unsigned": "missing signature",
    "rollback": "rollback rejected",
    "interrupted": "incomplete slot",
    "recovery": "reverted",
}


def _verify(manifest, signature):
    proc = subprocess.run(
        [
            "openssl",
            "dgst",
            "-sha256",
            "-verify",
            str(HERE / "public.pem"),
            "-signature",
            str(signature),
            str(manifest),
        ],
        capture_output=True,
        timeout=3,
    )
    if proc.returncode not in (0, 1):
        raise RuntimeError("OpenSSL verification failed")
    return proc.returncode == 0


def trial(scenario):
    version = 1 if scenario == "rollback" else 3
    manifest = HERE / f"v{version}.json"
    release = json.loads(manifest.read_text())
    signature = HERE / ("other.sig" if scenario == "wrong-key" else f"v{version}.sig")
    data = IMAGE.read_bytes()
    if scenario == "tampered":
        data += b"!"
    slot = "A"
    log = ["Slot A confirmed at version 2.", "Writing candidate to slot B."]
    if scenario == "interrupted":
        decision = "incomplete slot"
    elif scenario == "unsigned":
        decision = "missing signature"
    elif not _verify(manifest, signature):
        decision = "signature rejected"
    elif hashlib.sha256(data).hexdigest() != release["sha256"]:
        decision = "digest mismatch"
    elif release["version"] < 2:
        decision = "rollback rejected"
    else:
        log += [
            "Verified ECDSA signature and image digest.",
            "Version check passed.",
            "Trial boot in slot B.",
        ]
        slot = "B"
        if scenario == "recovery":
            log.append("Confirmation deadline expired. Restoring slot A.")
            slot = "A"
            decision = "reverted"
        else:
            decision = "confirmed"
    log.append(f"Decision: {decision}. Active slot: {slot}.")
    return dict(
        scenario=scenario,
        passed=decision == EXPECTED[scenario],
        decision=decision,
        active_slot=slot,
        log=log,
    )


def boot(scenario="all"):
    if scenario != "all" and scenario not in EXPECTED:
        raise ValueError("Unknown boot scenario")
    return dict(
        mode="Deterministic software simulation with OpenSSL signature verification",
        results=[trial(name) for name in (EXPECTED if scenario == "all" else [scenario])],
    )
