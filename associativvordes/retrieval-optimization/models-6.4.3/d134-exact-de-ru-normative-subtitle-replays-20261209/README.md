# Stage 6.4.3: reproduce German subtitles, Russian subtitles and RNC

Each source was rebuilt twice. Preserve the distinctions between
raw counts, spelling aggregates, POS bins and lexical or sense IPM.

- DE OpenSubtitles 2018: native Hermit wordforms (1,157,685 rows),
  the historical German lookup table, post-lookup ligature normalization
  with fixed original divisor, and the original v8 exclusion ledger
  reproduce all 817,871 approved records byte for byte. All 666 recorded
  exclusions' IPMs reproduce before the final filtering.
- RU OpenSubtitles 2018: 1,423,050 native Hermit wordform rows reproduce
  the historical v8 wordform file (1,048,207 rows) using the raw
  normalization and v8 recorded exclusions. Pinned pymorphy3 and its
  Russian dictionary, using the original producer and its first parse
  for each isolated wordform, reproduce the approved 496,976-entry
  lemma file byte for byte.
- RNC: The original Sharoff word/POS table reproduces the full approved
  52,379-row ranked file and the independently archived historical
  output, byte for byte, using the original first raw frequency column.

These results verify source provenance and arithmetic, not exact
meaning-level frequencies. No accepted record, canonical frequency or
model representative was altered.
