# Firmware laboratory

The public simulator verifies signed manifests and models A/B slot selection. The image is a relocatable ELF object compiled from the bundled C identity module. No CPU emulation occurs in the public path. Each run starts at confirmed version 2 in slot A. Signature validation uses OpenSSL ECDSA P-256. A signed SHA-256 digest binds the candidate bytes and signed version field to each release. The other-key case presents a genuine signature from a different private key. The interruption and recovery cases model a stopped write and a missed confirmation deadline respectively. Slot state and rollback counters exist only during a run.

From the repository root, run:

```sh
python -c 'import json; from security.lab import boot; print(json.dumps(boot(), indent=2))'
python -m unittest firmware_lab.secure_boot.test_lab
```

To rebuild the fixture and its trust root, use a development checkout. Regeneration replaces the public key, signatures and reference digests. Private signing material lives in an automatically cleaned temporary directory.

```sh
gcc -c -Os -ffreestanding -fno-ident -o samples/identity.elf firmware_lab/test_firmware/identity.c
python firmware_lab/secure_boot/sign_fixtures.py
```

## QEMU research run

A separate local adapter runs Zephyr's upstream MCUboot multikey acceptance test on the MPS2 AN385 Cortex-M3 QEMU machine. It invokes Zephyr Twister, which builds both images, boots each signed application and checks serial output for the key ID and application banner. The adapter requires both runtime cases to pass. Logs and Twister JSON remain in a new temporary directory whose path is printed at startup.

Prepare a west workspace that includes the Zephyr test directory `tests/boot/mcuboot_multiple_keys`, MCUboot, imgtool, Zephyr SDK ARM toolchain, CMake, Ninja, QEMU and Zephyr's Twister dependencies. Activate the workspace's Python environment, export `ZEPHYR_BASE` pointing to its Zephyr repository, then run `python -m firmware_lab.emulator.run` from SentinelAI. The upstream lab uses development signing keys bundled with MCUboot.

This workstation lacked a configured Zephyr workspace, west and QEMU. Emulator boot and emulator logs remain unverified. The seven public state-model cases have independent tests. The upstream QEMU acceptance suite exercises two valid signing keys. [Zephyr setup](https://docs.zephyrproject.org/latest/develop/getting_started/index.html) · [Upstream runtime test](https://github.com/zephyrproject-rtos/zephyr/tree/main/tests/boot/mcuboot_multiple_keys) · [MCUboot design](https://docs.mcuboot.com/design.html)
