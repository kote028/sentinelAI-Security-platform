# Interview guide

**Walk through one finding.** Run the telemetry sample, select the unbounded copy diagnostic, inspect the source line and set its status to reviewing. Show the source hash, analyzer origin and report. Run the checked sample and discuss what zero diagnostics actually establish.

**Explain the model failure.** The training vocabulary and logistic weights use only the training groups. Test families were held out together. The model achieved F1 0.80 on ten generated functions and missed all five external Juliet positives. Discuss template differences, dataset size, class coverage, calibration and why manual review still matters.

**Explain the queue.** A project-scoped database row represents a request. A worker uses a row lock and SKIP LOCKED. Output and terminal state commit together. A worker crash rolls back the transaction, leaving work claimable. The tradeoff is a database transaction held during a bounded sample analysis.

**Explain the signing demo.** The public key authenticates a manifest that binds an image hash and version. The software state machine checks the digest and version before trial slot selection. The recovery scenario reverts an unconfirmed trial. Persistent counters and hardware key protection would need separate validation.

**Defend a prioritization choice.** Compare an exact-CVE result's source CVSS with its custom risk interval. Missing EPSS or exposure widens uncertainty. A local source diagnostic has no established product version and receives no automatic CVE association.

**Describe a boundary.** Show the test that attempts to download another guest's report. For local source ZIPs, explain the maximum expanded sizes and in-memory member reads. The public interface selects source-controlled paths.

## Resume wording
Built SentinelAI, a React and FastAPI firmware review workbench with project-scoped static findings, PostgreSQL job processing, CycloneDX inventory, signed-update simulation and downloadable assessments. Trained and evaluated three vulnerability-triage models, including a CPU-fine-tuned CodeBERT classifier and documented transfer failure on independent NIST Juliet examples.
