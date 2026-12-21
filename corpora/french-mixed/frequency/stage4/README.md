# French Mixed: complete-coverage annotation runner (Stage 4)

This directory is code and verified regression evidence. It is not a finished frequency list. `annotate_full.py` is the portable full recomputation path for the selected French Stanford Stanza Fast pipeline; unlike the production recovery path, it never reads earlier incomplete output. Use Python 3.11+, zstandard, Stanza 1.15.1, PyTorch 2.7.1 CPU, and French Stanza weights from v1.15.0. No automatic download is requested. Verify weights against `stanza.SHA256SUMS` relative to the models directory.

The input required to preserve block IDs/offsets is the private immutable **C03 parent** (233,466 documents / 46,125,253 source word units, SHA-256 `3d337327b102d4bba3e5b3940faf41052f790ba1c617159adfcffd3d0f1bffe0`). Three already-known excluded document ordinals never enter Stage 6 (`make_plan.py`); the final sealed surface corpus has **233,463 documents / 46,124,167 original word units**, SHA-256 `a3eb010a995809512662c7afc0c47b8c30f28638d29dc864a913a5acc8acbbb4`. Do not substitute the sealed file where the parent hash is required. See the [sealed-corpus release](../../releases/sealed-c03/). Neither corpus texts nor annotations are in Git.

```sh
export FR_STANZA_DIR=./stanza-models FR_ANNOT_OUT=./fr-annotation
export FR_C03_CORPUS=./private-c03-parent.jsonl.zst FR_WORKERS=2 FR_THREADS=2
python make_plan.py "$FR_C03_CORPUS" "$FR_ANNOT_OUT"
python test_chunk_batch.py annotate_full.py
python annotate_full.py "$FR_C03_CORPUS" 3d337327b102d4bba3e5b3940faf41052f790ba1c617159adfcffd3d0f1bffe0
python verify_spans.py
```

A block contains up to 300 source records or reaches 45,000 original words. NLP batches are capped by **both** 35 chunks and 48,000 characters, except historical blocks 4–19, whose verified predictions were produced with the same model and cap of 35 chunks but without the character cap. The exact executed grouping of every one of the first 2,849 documents was reconstructed from raw chunk lengths and annotation offsets. Batches of blocks 0–3 and 20–49 already match the 48,000-character configuration, including all 737 restored documents. A real tokenizer differs by one word on block 1 if earlier batching is reapplied there, so preserving the recorded batch geometry matters. Every chunk must produce a matching document object. The independent pass checks exact source identity/ordinal/metadata, monotonically ordered original character coordinates, and the presence of a prediction for every lexical chunk. Actual non-trivial normalizations or uncovered lexical fragments are inventoried separately, never asserted to be confirmed vocabulary. Word-level projections retained from before the correction are usable **only** after a full source/offset audit. `batch-coverage-repair.json` and `regression.json` report an observed regression in the old memory-limited runner, and its exact correction. Model input texts and private lists of affected document IDs are not disclosed.
