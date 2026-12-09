# Stage 6.4.3: exact English subtitle source replays (D137)

Independent process runs reproduced the approved Hermit / OpenSubtitles 2016 and 2018 v8 lemma lists byte for byte: 868,446 and 990,949 rows. The frozen lookup and historical exclusion ledgers are required inputs, not substitutions. The 2,614 and 3,288 ledger IPMs match before removal. Ranking is by descending source IPM then lemma. Compatibility mapping is selective and collisions sum the already rounded observations. No re-lemmatization, typed lexical allocation, representative change, release or production switch is implied.

Usage with pinned inputs (SHA-256 values in `proof.json`):
```sh
python3 exact_en_subtitles.py RAW_COUNTS LOOKUP_JSON_GZ APPROVED_JSON EXCLUSION_TSV OUTPUT_PROOF_JSON
```

Source reproduction does not establish exact frequencies for homonyms, senses, or parts of speech. In particular, the German Leipzig count list still lacks a verified original producer and source edition. Three public candidate news corpora fail a direct denominator check; this is a negative match, not a coverage claim.
