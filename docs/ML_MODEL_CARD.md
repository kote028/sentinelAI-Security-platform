# Model card

SentinelAI serves a TF-IDF logistic regression checkpoint trained on 48 original C micro-functions. It estimates whether a human should inspect a function for a missing defensive check. On 11 unique functions from five independent Juliet files, it flagged **zero of five** labeled weaknesses. A low output offers no evidence that code is secure. Use the model to demonstrate and study triage, alongside static findings and manual review.

## Training and evaluation

The model uses sublinear term counts, smoothed IDF, L2 normalization, unigrams and adjacent token pairs. The training fold alone determines vocabulary, IDF and coefficients. A balanced logistic loss offsets the slight label imbalance. The comparison model uses 50 depth-two XGBoost trees over token count, branches, operators, allocation calls and memory/string API counts. Each group contains both sides of an original task. After duplicate filtering the train, validation and test folds contain 27, 10 and 10 functions. Binary threshold 0.5 was fixed in advance. Both models saw identical folds. The [evaluation artifact](../ml/evaluation/results.json) records group assignments, counts, measured CPU latency, hashes and library versions.

| Held-out set and model | Accuracy | Precision | Recall | F1 | Macro F1 | ROC-AUC | Average precision | False-positive rate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Original fixtures, logistic | .80 | .80 | .80 | .80 | .80 | .96 | .967 | .20 |
| Original fixtures, XGBoost | .60 | .667 | .40 | .50 | .583 | .72 | .789 | .20 |
| External Juliet, logistic | .545 | 0 | 0 | 0 | .353 | .533 | .492 | 0 |

Average precision summarizes the precision-recall curve using stepwise integration. Each internal test error changes accuracy by ten percentage points. The external set is also small and the source files share generator templates. Code length and guard tokens can correlate with labels. Scores have no calibration for deployed firmware. Context from callers, preprocessor configurations and other translation units can change the classification. Labels do not support evaluation by CWE, CVE or exploitability. Inspect [external confusion counts](../ml/evaluation/juliet.json) and the [learning curve and model comparison](../ml/evaluation/comparison.png).

## Reproduce

From the repository root, run the following commands in a virtual environment. The trainer exports JSON coefficients and checks their predictions against scikit-learn. Runtime inference needs only the Python standard library.

```sh
python -m pip install -r ml/requirements-training.txt
python -m ml.training.train
python -m ml.evaluation.external
python -m unittest discover -s ml/tests -v
```

Feed independently sourced, function-level rows with `--dataset data.jsonl --out /tmp/sentinel-experiment`. This preserves the public checkpoint. Group identifiers must reflect repositories for real-world code or explicitly named task families for synthetic data.

## CodeBERT research workflow

The optional trainer tokenizes function bodies, runs AdamW fine-tuning, records per-epoch losses and selects the checkpoint with minimum held-out validation loss. It accepts a local copy of the pretrained encoder. Obtain a specific revision from Microsoft and record the revision in your experiment notes. Run from an environment with sufficient RAM for encoder weights, gradients and optimizer state. Every run uses seed 41 and safetensors for checkpoints. The project ships no evaluated CodeBERT weights. The development machine has no available CUDA device or cached pretrained CodeBERT weights. [Microsoft CodeBERT](https://huggingface.co/microsoft/codebert-base)

```sh
python -m pip install -r ml/requirements-codebert.txt
python -m ml.training.codebert --checkpoint /path/to/codebert-base --dataset data.jsonl --out /tmp/codebert-run
```
