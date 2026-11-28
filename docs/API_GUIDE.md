# API guide
Start the stack and open `/api/docs` on its origin for the Swagger interface. The checked-in machine-readable contract is in [openapi.json](openapi.json). Browser requests use same-origin credentials. Tokens are issued as HttpOnly cookies. State-changing cross-origin requests are rejected.

| Action | Endpoint | Result |
|---|---|---|
| Create temporary workspace | POST /api/guest | One-hour guest session and initial project |
| Create persistent account | POST /api/register | JSON username and password, member session |
| Sign in or rotate | POST /api/login, POST /api/refresh | New session cookies |
| View or update profile | GET or PATCH /api/me | Public account identity |
| Manage projects | GET or POST /api/projects, DELETE /api/projects/{pid} | Owner-scoped project data |
| List bundled C files | GET /api/samples | Identifiers, filenames and text |
| Analyze approved sample | POST /api/projects/{pid}/scans | JSON sample_id, completed scan with evidence |
| Schedule fixed-sample work | POST /api/projects/{pid}/jobs | HTTP 202 when worker mode is enabled |
| Observe job | GET /api/projects/{pid}/jobs/{jid}/events | Finite SSE stream of state transitions |
| Review history | GET /api/projects/{pid}/scans | Scan list with findings |
| Compare scans | GET /api/projects/{pid}/comparison?before=ID&after=ID | Added, absent and retained evidence |
| Triage finding | PATCH /api/projects/{pid}/findings/{fid} | JSON status of open, reviewing or resolved |
| Download report | GET /api/projects/{pid}/scans/{sid}/report/{format} | PDF, JSON, CSV or SARIF |
| Inspect lab | GET /api/projects/{pid}/lab/{name} | boot, sbom, binary or parser evidence |
| Inspect intelligence | GET /api/intel/{cve} | Exact identifier, sources, triage estimate and missing inputs |
| Inspect model or predict | GET /api/model, POST /api/inference | Evaluation or a bundled sample prediction |
| Retrieve guidance | POST /api/assistant | JSON question, answer and citations |
| Probe service | GET /api/health, GET /api/metrics | Database schema readiness and process counters |

Requests to another tenant's project return 404. Invalid inputs return 422, capacity limits return 429 and disabled queue operations return 503. A concurrent scan-slot collision returns 409 and can be retried. Reports include static findings even when the model returns a low signal.

The model response includes individual metrics for TF-IDF logistic regression, XGBoost and fine-tuned CodeBERT. For the encoder the recorded latency is batched milliseconds per function. The lexical baseline reports median single-function time. Independent Juliet checks are included alongside the internal fixture results.

Use POST /api/intel/{cve}/priority to supply criticality, exposure and confidence on a 0–1 scale. The result includes per-factor contributions, coverage and an uncertainty interval.

Registered owners can grant a registered reviewer project access with POST /api/projects/{pid}/members and a username. GET lists project reviewers. DELETE /api/projects/{pid}/members/{user_id} revokes access and clears the user's assignments in that project. Reviewers can inspect and triage findings. Only the owner can manage membership or delete the project. PUT /api/projects/{pid}/findings/{fid}/assignment accepts a project reviewer's username or null. Assistant turns remain private to the caller and are available through GET /api/assistant/history.
