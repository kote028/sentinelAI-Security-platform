# Threat model
The public boundary accepts short JSON requests, opaque session cookies and fixed sample identifiers. Uploaded firmware and arbitrary target execution have no public handler. The local emulator and parser compiler run only from source-controlled commands. A compromised research dependency remains a supply-chain risk.

| STRIDE concern | Asset and control | Residual risk |
|---|---|---|
| Spoofing | Argon2id credentials, random session secrets, hashed database tokens, refresh rotation and expiry | A stolen active cookie works until expiry or revocation |
| Tampering | Fixed paths, typed inputs, parameterized ORM, scoped updates, ECDSA verification | A compromised build or signing trust root can change fixtures |
| Repudiation | Transactional audit rows record account, scan and remediation operations | Database administrators can modify records |
| Information disclosure | Owner and explicit reviewer membership checks, private database network, no raw request-body logging | Operator and backup access remains privileged |
| Denial of service | Rate and body limits, per-project quotas, bounded subprocesses, container CPU and memory limits | Shared IP limits affect legitimate clients; slow upstreams consume worker threads |
| Elevation of privilege | No command fields, fixed local paths, non-root application containers, no Docker socket | Runtime and dependencies still require patching |

The downloadable reports contain source evidence from the selected fixture. Public operators should protect the database volume and restrict logs and backups. Model output is an uncalibrated review signal. Each secure boot run starts with simulated state and a published verification key.
