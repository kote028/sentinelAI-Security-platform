# Data provenance

## Original corpus

The 48 short examples in `ml/datasets/fixtures.py` were authored for SentinelAI and are covered by the repository license. Each of 24 task families has an explicit input contract and a positive/negative pair. The positive violates the stated contract. All labels are review labels, including portability and reliability risks. Functions assume valid supporting declarations. They are read as text. Neither the contract text nor the group identifier enters the model.

Training removes comments, abstracts string literals and discards function signatures. It removes exact token-stream duplicates and filters functions with token five-gram Jaccard similarity of at least 0.90 to a previously retained function. Conflicting exact labels fail the run. One near duplicate was dropped. Groups are shuffled with seed 41 and allocated whole to train, validation or test. Literal and identifier changes and refactorings can evade this similarity filter. Keep forks, shared vendors and upstream variants under the same group if importing new data.

## Juliet v1.3

Five public-domain C baseline files contribute an external transfer check. Three source families concern unexpected sign extension, a missing switch break and uncontrolled allocation. The manifest in `ml/datasets/juliet.py` specifies exact members. Each of 12 derived JSONL records carries source path, original function name, file SHA-256, a normalized function body and the suite's binary label. The extractor selects individual baseline bad and good functions and skips wrapper functions. It operates on source text. One duplicate was excluded for evaluation. The original author is the NSA Center for Assured Software. NIST describes the US public-domain status and CC0 availability for foreign rights. [NIST SARD suite 112](https://samate.nist.gov/SARD/test-suites/112)

To regenerate, download the ZIP using the Download link on the NIST page. Run the following commands. The extractor verifies NIST's published whole-file digest before opening archive members. The development download ended early. The included records came from complete members readable in that partial download. Whole-archive verification remains outstanding for that run.

```sh
python -m ml.datasets.juliet /path/to/juliet.zip > /tmp/juliet.jsonl
diff ml/datasets/juliet-evaluation.jsonl /tmp/juliet.jsonl
python -m ml.evaluation.external
```

## Additional research datasets

Big-Vul and Devign are optional local imports. Their contents are excluded from the repository. Review each release's terms, upstream source licenses and redistribution permissions, and keep provenance records before using imported code or releasing trained artifacts.

- Download the function-level Big-Vul release using the publisher's data link, then convert a CSV with `project`, `func_before` and `vul` columns using `python -m ml.datasets.import_public bigvul data.csv > /tmp/bigvul.jsonl`. A CVE-associated commit can touch unrelated functions. Inspect label quality before using it to evaluate function classification. [Big-Vul publisher](https://github.com/ZeoVan/MSR_20_Code_vulnerability_CSV_Dataset)
- Download Devign from the researchers' partial dataset link or Microsoft's download instructions. Retain the original JSON array with project provenance. Convert it using `python -m ml.datasets.import_public devign functions.json > /tmp/devign.jsonl`. Microsoft's benchmark JSONL omits project identifiers. The trainer requires at least five groups for its three-fold protocol. A release with fewer repositories can be an external evaluation set or part of a richer, provenance-checked corpus. [Devign researchers](https://sites.google.com/view/devign) · [Microsoft acquisition notes](https://github.com/microsoft/CodeXGLUE/tree/main/Code-Code/Defect-detection)

For a multi-source study, normalize aliases for the same repository, combine the JSONL locally, review class counts by repository, then run `python -m ml.training.train --dataset /tmp/functions.jsonl --out /tmp/research-run`. The candidate index for near-duplicate detection is in memory. Benchmark runtime and memory on a subset before scaling to a full release. The distributed metrics cover original fixtures and the small Juliet transfer set only.
