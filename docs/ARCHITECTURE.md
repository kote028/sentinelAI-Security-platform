# System architecture
The HTTP application serves a small fixed catalog. A scan commits source identity, diagnostic provenance, model output and findings in one transaction. Project ownership and explicit reviewer membership filters apply before accessing reports, lab results and scan comparisons. A worker can claim a queued job with PostgreSQL SKIP LOCKED and commits the completed scan and job state together.

```mermaid
flowchart LR
  UI[React / Monaco] --> Proxy[Nginx]
  Proxy --> API[FastAPI]
  API --> DB[(PostgreSQL)]
  Worker[Fixed-sample worker] --> DB
  API --> Review[Static rules and model]
  Worker --> Review
  API --> Labs[Signed update, ELF, SBOM and parser evidence]
  API --> Retrieval[Local guidance corpus]
  API --> Intel[NVD / FIRST / CISA]
```

## Evidence flow
```mermaid
flowchart LR
  Source[Bundled C] --> Rules[Static diagnostics]
  Source --> Model[TF-IDF classifier]
  Rules --> Evidence[Line, rule, origin and hash]
  Model --> Evidence
  Evidence --> Triage[Analyst status]
  Triage --> Export[PDF / JSON / CSV / SARIF]
```

## Queued scan
```mermaid
sequenceDiagram
  participant U as Browser or API client
  participant A as API
  participant D as PostgreSQL
  participant W as Worker
  U->>A: Submit approved sample ID
  A->>D: Check owner and enqueue
  A-->>U: 202 and job ID
  W->>D: Lock next queued row
  W->>W: Analyze fixed sample
  W->>D: Store findings and terminal state
  U->>A: Subscribe to scoped events
  A-->>U: State and completed scan ID
```

## Stored records
```mermaid
erDiagram
  USERS ||--o{ SESSIONS : authenticates
  USERS ||--o{ PROJECTS : owns
  USERS ||--o{ AUDIT_LOGS : generates
  USERS ||--o{ PROJECT_MEMBERS : joins
  PROJECTS ||--o{ PROJECT_MEMBERS : grants
  USERS ||--o{ ASSISTANT_TURNS : asks
  USERS ||--o{ FINDING_ASSIGNMENTS : receives
  FINDINGS ||--o| FINDING_ASSIGNMENTS : assigns
  PROJECTS ||--o{ SCANS : contains
  PROJECTS ||--o{ SCAN_JOBS : schedules
  SCANS ||--o{ FINDINGS : records
  SCAN_JOBS }o--o| SCANS : produces
```

## Deployment
```mermaid
flowchart TB
  Internet --> TLS[Host TLS proxy]
  TLS --> Web[Loopback web container]
  Web --> API[API container]
  API --> DB[(Private database)]
  Worker[Worker container] --> DB
  Migrate[One-shot migrator] --> DB
```

The local research path also includes a compiled Cortex-M3 guest verifier and application. QEMU produces serial logs independently from the web simulator. Emulation runs through a local command with fixed inputs. [Guest verification evidence](../reports/emulator/results.json)
