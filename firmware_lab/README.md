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

## Verified bare-metal QEMU lab

A repository-built bootloader runs in an emulated Cortex-M3. OpenSSL generates two temporary Ed25519 keys and signs a separately linked C application. The bootloader embeds the release public key and uses Monocypher to verify the candidate at its linked address before transferring control. A valid signature produces the application's UART banner. A modified candidate and a signature from the other key each produce a rejection. QEMU runs with networking disabled and the UART is its only evidence channel.

Install or provide Clang with ARM support, LLD, ARM GNU objcopy, QEMU system ARM, OpenSSL and Python. The dependency archive is checked against its pinned SHA-512 digest before the builder reads its four source/header files. The run generates keys in a temporary directory and deletes them at exit. From the project root:

```sh
curl -fL https://monocypher.org/download/monocypher-4.0.3.tar.gz -o /tmp/monocypher-4.0.3.tar.gz
python -m firmware_lab.emulator.arm_lab /tmp/monocypher-4.0.3.tar.gz --output /tmp/sentinel-boot-evidence
```

On this workstation, QEMU 11.1.3 and Clang 23.1.5 produced all three expected results. The signed candidate reached its application entry point. Both rejected candidates stopped in the guest bootloader. The recorded report contains candidate digests and the guest UART files. This bare-metal exercise verifies signatures on a fixed-size application and has no persistent rollback counter. [Recorded emulator report](../reports/emulator/results.json) · [Monocypher source release](https://monocypher.org/download/) · [QEMU MPS2 documentation](https://www.qemu.org/docs/master/system/arm/mps2.html)

## Zephyr and MCUboot research run

A separate local adapter runs Zephyr's upstream MCUboot multikey acceptance test on the MPS2 AN385 Cortex-M3 QEMU machine. It invokes Zephyr Twister, which builds both images, boots each signed application and checks serial output for the key ID and application banner. The adapter requires both runtime cases to pass. Logs and Twister JSON remain in a new temporary directory whose path is printed at startup.

Prepare a west workspace that includes the Zephyr test directory `tests/boot/mcuboot_multiple_keys`, MCUboot, imgtool, Zephyr SDK ARM toolchain, CMake, Ninja, QEMU and Zephyr's Twister dependencies. Activate the workspace's Python environment, export `ZEPHYR_BASE` pointing to its Zephyr repository, then run `python -m firmware_lab.emulator.run` from SentinelAI. The upstream lab uses development signing keys bundled with MCUboot.

The zero-hardware GitHub runner passed both key cases on pinned Zephyr revision add26c03d61f and board mps2/an385. The repository includes the [Twister results](../reports/emulator/zephyr-twister.json) and the [verification run](https://github.com/kote028/sentinelAI-Security-platform/actions/runs/46403616440). The seven public state-model cases have independent tests. The upstream QEMU acceptance suite exercises two valid signing keys. [Zephyr setup](https://docs.zephyrproject.org/latest/develop/getting_started/index.html) · [Upstream runtime test](https://github.com/zephyrproject-rtos/zephyr/tree/main/tests/boot/mcuboot_multiple_keys) · [MCUboot design](https://docs.mcuboot.com/design.html)
