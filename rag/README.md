# Local evidence assistant

The assistant returns an extract from the curated security library with its editorial title and official source URL. The lexical retriever uses BM25 term weights. Semantic mode encodes titles, keywords and passages with the Apache-2.0 MiniLM sentence transformer and retrieves the nearest normalized vector by inner product with FAISS. The index is rebuilt in memory on first use from the verified local model files. A cosine similarity below 0.32 triggers abstention. This threshold is an engineering choice and has no probability interpretation.

Ingestion accepts up to 32 repository-owned documents within a 64 KiB corpus, validates HTTPS citation hosts, and splits text into 80-word passages with 12-word overlap. Source text and queries only participate in retrieval. Answers quote the chosen editorial passage and retain its source. The public interface has no document upload or tool execution path. Both modes operate without API keys or an LLM service.

## Optional CPU setup

Use a dedicated research environment with Python 3.11, a compatible CPU PyTorch build, and the optional dependencies. Only the operator's explicit download command contacts Hugging Face. The loader requires an absolute local directory. The manifest verifies ten files by length and SHA-256, including the safetensors checkpoint, tokenizer and pooling settings. Keep the model outside the Git repository. [Model card](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) · [Sentence Transformers documentation](https://sbert.net/docs/package_reference/sentence_transformer/SentenceTransformer.html)

```sh
python -m pip install -r rag/requirements.txt
python -m rag.fetch_model /tmp/sentinel-minilm
export SENTINEL_RAG_MODE=semantic
export SENTINEL_RAG_MODEL_DIR=/tmp/sentinel-minilm
export HF_HUB_OFFLINE=1
export OMP_NUM_THREADS=2
python -m rag.evaluate --output /tmp/sentinel-semantic-evaluation.json
python -m unittest -v rag.test_retrieval
```

Start the API from the environment containing the semantic dependencies and backend requirements. Each API process keeps one model and one index. If an optional dependency or verified checkpoint is missing, a response explicitly labels its lexical fallback. The evaluation command treats fallback as an error when semantic mode is requested. Leave `SENTINEL_RAG_MODE` unset for the dependency-free public default.

## Recorded evaluation

The checked-in suite contains twelve answerable questions and four unrelated questions whose expected result is abstention. A correct retrieval requires the exact editorial source title. The evaluation used a real CPU-loaded MiniLM checkpoint at revision `1110a243fdf4706b3f48f1d95db1a4f5529b4d41`, PyTorch 2.3.0, Sentence Transformers 3.4.1, Transformers 4.48.3, FAISS CPU 1.7.4 and NumPy 1.24.3. A local Python 3.9.21 research interpreter was available for this run. The public API has a separate Python environment.

| Retriever | Correct source | Correct abstention |
| --- | ---: | ---: |
| Lexical | 12/12 | 4/4 |
| MiniLM + FAISS | 11/12 | 4/4 |

The semantic model missed one EPSS time-horizon question. These are authored smoke questions about ten short passages. They do not measure general cybersecurity QA accuracy. The first case includes model/index startup in its recorded latency. [Question set](questions.json) · [Semantic results](semantic-results.json) · [Lexical results](lexical-results.json) · [Model manifest](model.json)
