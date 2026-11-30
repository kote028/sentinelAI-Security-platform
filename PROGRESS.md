# Verification ledger
## Phase 1
Initialized a dedicated repository on Arch Linux. Verified 12 logical CPUs, about 8 GiB available RAM and 153 GiB free workspace disk at inspection. GCC, Node, Chromium, PostgreSQL, OpenSSL and Python are present. Docker, Cppcheck, Clang-Tidy, Semgrep, Syft, Grype and QEMU ARM were absent from PATH. Optional heavyweight research tools require separate installation. No system packages changed.
## Phase 2 — Three identity and access tests passed. The initial SQLite migration applied. Isolated API tests exercised registration, refresh, guest separation, origin checks and request size limits.
## Phase 3 — Checked both sample scans. The telemetry review produced CWE-120 and CWE-134 diagnostics. The checked counterpart produced zero built-in diagnostics.
## Phase 5 — Parsed the signed fixture ELF and generated a CycloneDX manifest inventory. Exact-ID lookup returned the attributed NVD/EPSS/KEV snapshot. Full toolchain inventory needs Syft and Grype.
## Phase 6 — Recompiled the finite-domain C parser contract under UBSan. All 1,280 contract checks passed. The public API reads the resulting record.
## Phase 7 — Seven software update scenarios passed with actual OpenSSL verification and image digest checks. Recorded decisions and simulated slot transitions are in reports/boot.json.
## Phase 8 — Integrated cited extractive retrieval, CPU inference, per-project evidence and four assessment formats. Six API tests passed including cross-tenant report denial and checking actual PDF bytes.
## Phase 4 — Trained two models twice on grouped owned fixtures. Byte-identical checkpoints reproduced. Internal logistic F1 0.80 on ten functions. Frozen model missed all five positives among eleven external Juliet functions. Five ML tests passed. CodeBERT pipeline supplied without trained weights.
## Phase 9 — React production build, three component tests and a Chromium user journey passed. Captured docs/dashboard.png from the running app. The journey included scan creation, evidence, remediation, report download, boot verification and mobile navigation.

## Phase 10 — hardening and research verification
Tested access-token expiration and refresh revocation, reviewed owner-scoped queue events, implemented read-only local source ZIP and raw image inspection, and verified migration parity. A second PostgreSQL migration adds durable task claims. Eight PostgreSQL API tests passed. The production proxy plus built frontend passed the real Chromium workflow, including member refresh.

## Research follow-up
Verified a genuine Syft 1.57.2 CycloneDX inventory and Cppcheck 2.22.0 on the bundled target. All three bare-metal Cortex-M3 QEMU signature scenarios passed twice with fresh keys. Seven host-side A/B simulation scenarios are separate from this evidence. Fine-tuned CodeBERT for three epochs on CPU and measured F1 0.00 on the internal and external test sets at threshold 0.5.

## Phase 11 — packaging
Added demo and offline research Docker profiles, health checks, a restricted SQL runtime role, local HTTPS deployment instructions, and a release workflow gated by tests and production approval. Docker Compose v5.8.0 validated the service definitions. Application-level smoke tests used the production Nginx configuration and built assets. Container startup must be checked against a running Docker Engine.

## Phase 12 — portfolio evidence
Recorded a real dashboard screenshot, generated four assessment formats, published measured service timings and documented the actual QEMU and model outcomes. Verified the NIST archive SHA-256 and reproduced all 12 original extraction records. Public hosting requires explicit authorization and a deployment target.

## Deployment preflight and follow-up
The signed standalone Docker Compose CLI parsed the demo and offline research configurations. Docker Engine is absent. Attempting the system installation stopped at the administrator authentication boundary (`sudo: a password is required`). No system packages changed. The native production-path browser smoke test passed. Remote account access and deployment have not been authorized.

Completed the optional CPU MiniLM/FAISS retrieval path and recorded 11 correct first citations on 12 authored questions, with four correct abstentions. Added private conversation persistence, registered reviewer grants, revocation and finding assignment.

## Current checkpoint
Phase 11 container execution and Phase 12 public verification remain open. Native QA passed 42 Python tests and 17 subtests with 2 research-dependency skips, 90.96% backend statement coverage, 9 PostgreSQL API tests, 6 frontend tests and the production browser journey. The optional retraining and semantic-inference tests also passed separately in their respective model environments.

## Public frontend milestone
Published the reviewed source to the personal public repository and verified the GitHub main commit. Preserved the pre-publication author metadata on a local-only branch. Gitleaks reported zero matches in 18 commits and in the exported release tree. Published the read-only assessment on Vercel Hobby and verified the actual public alias anonymously with Playwright. The live backend is a separate deployment gate. See LIVE_TEST_REPORT.md for the distinction between local and hosted outcomes.

## Phase 11 hosted verification

Commit add048d passed backend, frontend, source-security, demo container and research container jobs. The demo ran with PostgreSQL on a hosted Linux runner. The research job ran the fixed parser contract, static review and Cortex-M3 signature trials under the offline Compose profile. The optional VPS release job was skipped. Local Chromium also completed its guest and member workflow after restarting the development services. Phase 12 hosted API verification remains open. [Verification run](https://github.com/kote028/sentinelAI-Security-platform/actions/runs/46178274519)

## Public full-stack release

The Vercel workbench now uses a Free Render Docker backend and a restricted role on Neon Free PostgreSQL. Hosted Chromium exercised the guest workflow, member session rotation, findings, reports and mobile layout. Live upstream intelligence and the shared demo identity quota have separate evidence. The upstream Zephyr/MCUboot signing suite passed both keys on QEMU and the fixed parser contract measured seven of ten instrumented branches. See [hosted verification](LIVE_TEST_REPORT.md) and [Twister results](reports/emulator/zephyr-twister.json).
