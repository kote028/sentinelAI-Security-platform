"""Build and boot fixed Cortex-M3 firmware, capturing UART evidence for three signatures."""

import argparse
import hashlib
import json
import subprocess
import tarfile
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ARM = Path(__file__).with_name("arm")
LIBRARY_SHA512 = (
    "40904ada5c7ee4f7741733e38b69a30a4b0561cbffba5ffe7c2dce16136d5402"
    "51ec0d9056ff606510d3b5b708fb8a40db7e0870d4a0b2dc17ba2bfb880f8965"
)


def library(archive, build):
    if hashlib.sha512(archive.read_bytes()).hexdigest() != LIBRARY_SHA512:
        raise ValueError("Expected the published Monocypher 4.0.3 archive")
    with tarfile.open(archive) as tar:
        for name in (
            "monocypher.c",
            "monocypher.h",
            "optional/monocypher-ed25519.c",
            "optional/monocypher-ed25519.h",
        ):
            member = tar.extractfile("monocypher-4.0.3/src/" + name)
            (build / Path(name).name).write_bytes(member.read())


def run_checked(*args, cwd=None):
    return subprocess.run(args, cwd=cwd, check=True, stdout=subprocess.PIPE, timeout=90).stdout


def compile_images(build):
    flags = [
        "clang",
        "--target=arm-none-eabi",
        "-mcpu=cortex-m3",
        "-mthumb",
        "-Os",
        "-nostdlib",
        "-ffreestanding",
        "-ffunction-sections",
        "-fdata-sections",
        "-fuse-ld=lld",
        "-Wl,--gc-sections",
        "-I",
        str(build),
    ]
    run_checked(
        *flags,
        "-Wl,-T," + str(ARM / "application.ld"),
        ARM / "application.c",
        "-o",
        "application.elf",
        cwd=build,
    )
    run_checked(
        "arm-none-eabi-objcopy", "-O", "binary", "application.elf", "application.bin", cwd=build
    )
    data = (build / "application.bin").read_bytes()
    if not 1 <= len(data) <= 65536:
        raise ValueError("Candidate exceeds the static memory map")
    for key in ("release", "other"):
        run_checked("openssl", "genpkey", "-algorithm", "ED25519", "-out", key + ".key", cwd=build)
        run_checked(
            "openssl",
            "pkeyutl",
            "-sign",
            "-rawin",
            "-inkey",
            key + ".key",
            "-in",
            "application.bin",
            "-out",
            key + ".sig",
            cwd=build,
        )
    der = run_checked(
        "openssl", "pkey", "-in", "release.key", "-pubout", "-outform", "DER", cwd=build
    )
    if len(der) != 44 or der[:-32].hex() != "302a300506032b6570032100":
        raise ValueError("Expected a DER Ed25519 public key")
    key_bytes = ", ".join(f"0x{b:02x}" for b in der[-32:])
    (build / "trust.h").write_text(
        f"static const uint8_t trusted_public_key[32] = {{{key_bytes}}};\n"
        f"#define IMAGE_LENGTH {len(data)}u\n"
    )
    run_checked(
        *flags,
        "-Wl,-T," + str(ARM / "boot.ld"),
        ARM / "boot.c",
        "monocypher.c",
        "monocypher-ed25519.c",
        "-o",
        "boot.elf",
        cwd=build,
    )
    # Flip a single byte without altering the candidate length.
    (build / "tampered.bin").write_bytes(data[:-1] + bytes([data[-1] ^ 1]))


def boot_case(build, case, image, signature, output):
    expected = (
        b"SentinelAI application: telemetry ready"
        if case == "valid"
        else b"SentinelAI boot: signature rejected"
    )
    uart_path = build / (case + ".uart")
    command = [
        "qemu-system-arm",
        "-machine",
        "mps2-an385",
        "-cpu",
        "cortex-m3",
        "-display",
        "none",
        "-monitor",
        "none",
        "-nic",
        "none",
        "-serial",
        "file:" + str(uart_path),
        "-kernel",
        "boot.elf",
        "-device",
        f"loader,file={image},addr=0x00100000,force-raw=on",
        "-device",
        f"loader,file={signature},addr=0x00110000,force-raw=on",
    ]
    with subprocess.Popen(command, cwd=build, stderr=subprocess.PIPE) as proc:
        try:
            until = time.monotonic() + 8
            while time.monotonic() < until:
                if proc.poll() is not None:
                    raise RuntimeError(proc.stderr.read().decode(errors="replace"))
                if uart_path.exists() and expected in uart_path.read_bytes():
                    break
                time.sleep(0.02)
            else:
                uart = uart_path.read_bytes() if uart_path.exists() else b""
                raise RuntimeError("Missing expected UART event: " + repr(uart))
        finally:
            proc.terminate()
            proc.wait(timeout=3)
    log = uart_path.read_text()
    if case != "valid" and "telemetry ready" in log:
        raise RuntimeError("Rejected image started")
    (output / (case + ".log")).write_text(log)
    return {
        "case": case,
        "outcome": "accepted" if case == "valid" else "rejected",
        "uart": case + ".log",
        "sha256": hashlib.sha256((build / image).read_bytes()).hexdigest(),
    }


def run(archive, output):
    from datetime import datetime, timezone

    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="sentinel-arm-") as tmp:
        build = Path(tmp)
        library(archive, build)
        compile_images(build)
        rows = [
            boot_case(build, case, image, signature, output)
            for case, image, signature in (
                ("valid", "application.bin", "release.sig"),
                ("tampered", "tampered.bin", "release.sig"),
                ("wrong-key", "application.bin", "other.sig"),
            )
        ]
        result = dict(
            recorded_at=datetime.now(timezone.utc).isoformat(),
            board="mps2-an385",
            verifier="Monocypher 4.0.3 Ed25519, compiled into guest bootloader",
            emulator=run_checked("qemu-system-arm", "--version").decode().splitlines()[0],
            compiler=run_checked("clang", "--version").decode().splitlines()[0],
            cases=rows,
        )
        (output / "results.json").write_text(json.dumps(result, indent=2) + "\n")
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("archive", type=Path, help="Verified monocypher-4.0.3.tar.gz")
    p.add_argument("--output", type=Path, default=ROOT / "reports/emulator")
    args = p.parse_args()
    run(args.archive, args.output)
