# Interview guide

**Walk through one finding.** Run the telemetry sample, select the unbounded copy diagnostic, inspect the source line and set its status to reviewing. Show the source hash, analyzer origin and report. Run the checked sample and discuss what zero diagnostics actually establish.

**Explain the model failure.** The training vocabulary and logistic weights use only the training groups. Test families were held out together. The model achieved F1 0.80 on ten generated functions and missed all five external Juliet positives. Discuss template differences, dataset size, class coverage, calibration and why manual review still matters.

**Explain the queue.** A project-scoped database row represents a request. A worker uses a row lock and SKIP LOCKED. Output and terminal state commit together. A worker crash rolls back the transaction, leaving work claimable. The tradeoff is a database transaction held during a bounded sample analysis.

**Explain the signing demo.** The public key authenticates a manifest that binds an image hash and version. The software state machine checks the digest and version before trial slot selection. The recovery scenario reverts an unconfirmed trial. Persistent counters and hardware key protection would need separate validation.

**Defend a prioritization choice.** Compare an exact-CVE result's source CVSS with its custom risk interval. Missing EPSS or exposure widens uncertainty. A local source diagnostic has no established product version and receives no automatic CVE association.

**Describe a boundary.** Show the test that attempts to download another guest's report. For local source ZIPs, explain the maximum expanded sizes and in-memory member reads. The public interface selects source-controlled paths.

## Project description
SentinelAI is a software-only firmware security workbench. Reviewers scan bundled embedded C examples, inspect line-level diagnostics, triage findings and export assessments. The platform combines source evidence, a CPU classification baseline, signed-update experiments and a locally evaluated retrieval assistant.

## Resume bullets

- Built a React and FastAPI firmware review application with PostgreSQL persistence, owner-managed reviewer access, expiring guest sessions, and PDF, JSON, CSV and SARIF assessment exports.
- Trained and compared logistic regression, XGBoost and CodeBERT on held-out function families. Documented the baseline's F1 of 0.80 on ten internal examples and its zero recall on five positive external Juliet examples.
- Verified seven signed-update scenarios in software and three Ed25519 firmware verification cases on an emulated Cortex-M3, preserving UART logs and image digests.
- Automated desktop and mobile Chromium workflows and isolated PostgreSQL API checks covering source scans, remediation updates, session refresh and cross-tenant access denial.

- Deployed the restricted workbench on Vercel, Render and Neon PostgreSQL. Verified 15 hosted acceptance checks and two MCUboot signing-key cases in QEMU on the Zephyr MPS2 AN385 target.
