# German dlexDB producer parity

This reruns the original historical producer, not a reconstruction from the approved JSON. Two fresh output directories receive the same pinned source, frozen evidence cache, overrides, geography, and the three baseline blobs from repository commit `0bc0d2c8d1dcf5d720f8eda749c873a3e0a94963`. The historical producer is the ZIP-root `process_dlexdb.py` in the historical `dlexdb_audit.zip`, byte-identical to the separately supplied original. Only the small public proof and reproduction instructions belong in the repository; the historical private payloads are not included.

## Reproduce with authorized historic inputs

Place the original `lem.tsv`, ZIP-root `process_dlexdb.py`, `evidence.json.gz`, `manual_evidence.tsv`, `geographic_names.tsv`, `verify_loader.mjs`, and `repository-frequency-parser.mjs` together. Copy ZIP-root `baseline_manifest.json` to `baseline/manifest.json` and install the historical manifest's three exact files under `baseline/de/`. The producer refuses wrong baseline Git blob hashes and a cache tied to a different source. Verify the SHA-256 values in the receipt before starting.

```sh
for output in run1 run2; do
  PYTHONHASHSEED=0 python3 process_dlexdb.py --input lem.tsv --baseline baseline \
    --cache evidence.json.gz --overrides manual_evidence.tsv \
    --geographic-names geographic_names.tsv --out "$output"
  node verify_loader.mjs "$output/dlexdb.lemma.cleaned_ipm6.json"
done
cmp run1/dlexdb.lemma.cleaned_ipm6.json run2/dlexdb.lemma.cleaned_ipm6.json
sha256sum run{1,2}/dlexdb.lemma.cleaned_ipm6.json
gzip -dc run1/dlexdb_accepted.tsv.gz | sha256sum
gzip -dc run2/dlexdb_accepted.tsv.gz | sha256sum
```

The Python producer uses the standard library only (tested Python 3.12.16); the loader check uses Node.js v24.22.3 and no npm packages. No live dictionary retrieval, regeneration of upstream dictionary dumps, or fallback to current source versions was used. The optional prior-registry comparison is not part of the JSON producer and was not rerun.

The two outputs match the approved 13,390,990-byte file, SHA-256 `250342bb0f61447f955253ae2d7941c6507c0bbd81d449ff3f08e49ffc701cd4`. All 276,672 accepted rows match the original decompressed accepted TSV at SHA-256 `cd3b37919f14307d3b54a9fe10fdc54c6e703799733f983c003f007fd8b74dd6`. The receipt also records parity of the decompressed exclusions and new-lemmas logs. Compare decompressed TSV bytes because original gzip metadata can encode run time.

## Scope of the proof

The producer recomputes positive IPM from an original count over 122,322,977 corpus tokens using integer half-up rounding to six decimals. For normalized spelling collisions it preserves exactly one retained original observation, choosing maximum `(count, original spelling)`, not summing variant counts. Lexical evidence filters genuine and uncertain entries as well as noise. Consequently the result proves reproducibility of retained cleaned-list observations, not a sense or POS count, an exhaustive all-spelling lemma total, an upper bound for missing keys, or the coverage of the national associative inventory. No index change was made.
