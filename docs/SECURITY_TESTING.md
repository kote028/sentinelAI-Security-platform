# Verification record
The project was exercised on Arch Linux with Python 3.14, PostgreSQL, Node, GCC, OpenSSL and Chromium. The following checks cover different boundaries.

| Check | Observed outcome |
|---|---|
| Database | Applied Alembic revisions to a fresh PostgreSQL cluster, checked schema parity and passed API tests. Repeated SQLite migration and schema comparison. |
| Identity and tenant isolation | Verified registration, password handling, refresh rotation/revocation, guest access, profile permissions, project isolation and cross-tenant report denial. |
| Inputs and queue | Tested request-size rejection, cross-origin writes, invalid sample IDs, local archive limits and traversal rejection, queue completion, SSE and report bytes. |
| Browser | Opened guest workspace, scanned source, used Monaco, changed status, downloaded an assessment, ran secure boot, navigated on mobile and refreshed an expired member session. |
| Native research | 1,280 parser assertions under GCC UBSan, seven host-side update scenarios, three real Cortex-M3 QEMU guest scenarios and a digest-checked Syft inventory. |
| Frontend | TypeScript build and six Vitest tests passed. Monaco upgrade removed the production dependency advisory reported by npm audit. |
| Dependencies | pip-audit reported zero known advisories for the pinned backend lock at query time. The post-upgrade npm production audit reported zero known vulnerabilities. |

Reproduce with `make test`, `bash scripts/postgres-smoke.sh` and `.venv/bin/python scripts/production_smoke.py`. The last check expects a built frontend, local Nginx and Playwright Chromium or CHROMIUM_PATH. In a training environment, `python -m unittest discover -s ml/tests` runs the retraining test. In the lightweight environment it is skipped. The FastAPI test client emitted an HTTPX deprecation warning.

CI also defines filesystem secret and dependency checks, container image scanning and Compose smoke testing. Configuring those jobs does not establish a passing hosted run. Explicit deployment verification is recorded separately. [Pinned Python audit](../reports/python-advisories.json) · [Sample PDF assessment](../reports/telemetry.pdf) · [QEMU record](../reports/emulator/results.json)

## Final integrated run
The lightweight Python suite passed 42 tests and 17 subtests with 2 optional-dependency skips. Coverage of backend/app was 90.96% (604 of 664 measured statements). Both skipped scenarios passed in their dedicated environments: model retraining and actual offline semantic inference. Nine API tests also passed with a freshly migrated PostgreSQL cluster using the restricted runtime SQL role. The reviewer regression granted membership, assigned a finding, revoked access and checked isolation of conversation history.
