# SentinelAI
**AI-powered embedded firmware security and vulnerability intelligence platform**

SentinelAI gives a reviewer a traceable path from a C diagnostic to its source line, originating tool, remediation decision and exported assessment. The local application runs without a board, GPU, paid API key or external account.

**[Open the live SentinelAI workbench](https://sentinelai-security-platform.vercel.app/)** · [Swagger API documentation](https://sentinelai-api-w592.onrender.com/docs) · [API health](https://sentinelai-api-w592.onrender.com/health)

Select **Open demo workspace** to scan the bundled telemetry example, inspect a finding and download an assessment. The backend API base is `https://sentinelai-api-w592.onrender.com/api/v1`. The public deployment uses Vercel, a Free Render Docker service and Neon Free PostgreSQL. The first API request can take longer while the services wake up.

![Public guest workspace captured by Playwright](reports/hosted-qa/desktop.png)

[Hosted mobile screenshot](reports/hosted-qa/mobile.png) · [Release verification report](LIVE_TEST_REPORT.md)

## Run on Arch Linux
Use Python 3.14, Node 24 or newer, npm, Git, Make and OpenSSL. GCC is required for the local parser contract run. PostgreSQL supplies the optional background queue. Native development uses SQLite.

```sh
make setup
make dev
```

Open http://localhost:5173 and choose **Open demo workspace**. The app creates a guest project and scans the bundled telemetry source. Open a finding to inspect its highlighted line. Run the checked counterpart, change remediation status, then download an assessment. The verified local API base is http://localhost:8000/api/v1. [Swagger](http://localhost:8000/docs) · [Health](http://localhost:8000/health)

For a Compose installation, run `make demo` and visit http://localhost:8080. A single-host HTTPS configuration and rollback procedure are included. GitHub Actions verified both the demo Compose stack and the offline research container. [Container verification](https://github.com/kote028/sentinelAI-Security-platform/actions/runs/46178274519) [Deployment guide](docs/DEPLOYMENT.md)

## Workbench
| Area | Implemented behavior |
|---|---|
| Identity and projects | Argon2id, expiring guest sessions, rotating refresh credentials, owner-managed reviewer access, finding assignments and transactional audit events |
| Source review | Fixed C samples, line evidence, deterministic rules, optional Cppcheck/Clang-Tidy/Semgrep adapters, Monaco, review status and scan comparisons |
| ML | CPU logistic inference, trained XGBoost and fine-tuned CodeBERT comparisons, repository/group splits, checkpoint hashes and external Juliet evaluation |
| Firmware | Passive ELF inspection and local image metadata, SHA-256, entropy, sections, symbols and redacted indicators |
| Intelligence | Exact CVE lookups, source dates, CVSS/EPSS/KEV enrichment, cached results and explainable prioritization |
| Inventory | Bundled Syft CycloneDX report bound to the source manifest and local Grype adapter |
| Labs | Seven host-side signed-update scenarios, three Cortex-M3 QEMU signature trials and 1,280 recorded UBSan parser contract checks |
| Guidance and reports | Extractive security guidance with citations, interactive filtering, PDF, JSON, SARIF and CSV |

## Machine learning results
The internal test set contains ten functions from held-out fixture families. Logistic regression achieved F1 **0.80** and XGBoost achieved **0.50**. CodeBERT reached **0.00** at the fixed threshold after three training epochs. On eleven unique functions from five Juliet files, both the logistic model and CodeBERT missed **all five labeled weaknesses**. This is consequential when interpreting the dashboard's review signal. No classifier output confirms a vulnerability. [Model card](docs/ML_MODEL_CARD.md) · [Dataset provenance](docs/DATASET_DOCUMENTATION.md) · [Model comparison figure](ml/evaluation/all-models.png)

## Local research
```sh
.venv/bin/python -m security.static_analysis.local samples/telemetry.c
.venv/bin/python -m security.binary_analysis.local samples/identity.elf
make research
make train
make test
```

The local source reader also accepts bounded ZIP archives of authorized C/C++ files. It reads members in memory. The binary reader accepts ELF, Intel HEX, BIN and IMG. The public API exposes only approved fixtures. Install external analysis tools separately to enable their adapters. Missing tools appear explicitly in scan metadata. [Firmware lab](firmware_lab/README.md) · [Risk calculation](security/vulnerability_intelligence/README.md)

## Architecture and verification
React, Vite, TanStack Query, Recharts and Monaco form the frontend. FastAPI, SQLAlchemy and Alembic manage sessions, scans and findings. PostgreSQL handles durable worker claims. SQLite supports the lightweight development path. Nginx serves production assets and proxies the same-origin API.

- [Architecture, data flow, ER and deployment diagrams](docs/ARCHITECTURE.md)
- [API guide](docs/API_GUIDE.md) and [OpenAPI contract](docs/openapi.json)
- [Security testing](docs/SECURITY_TESTING.md), [benchmarks](docs/BENCHMARKS.md) and [threat model](docs/THREAT_MODEL.md)
- [Progress ledger](PROGRESS.md), [contributing](CONTRIBUTING.md) and [interview guide with resume wording](docs/INTERVIEW_GUIDE.md)

## Scope and future work
The portfolio MVP has a fixed public sample catalog. Binary metadata from raw images cannot establish a complete dependency inventory. SAST rules have limited context and external tool findings depend on installation. Assistant retrieval uses a curated local corpus. On 12 authored questions, lexical retrieval selected the intended citation 12 times and optional MiniLM + FAISS selected it 11 times. Both abstained on four unrelated questions. These results measure retrieval on a small test suite. [Retrieval evaluation](rag/README.md) Parser evidence covers a fixed input domain. The emulator adapter and public A/B simulator have different verification scopes.

Research extensions include broader licensed training data, field calibration, a larger independent retrieval benchmark and a fully exercised emulator matrix. The public workspace runs restricted guest scans and serves reports through the deployed API. See the progress ledger for deployment and research verification status.

Repository-authored code is licensed under Apache-2.0. Third-party dataset provenance is documented separately. [License](LICENSE)
