# Independent alternative candidate discovery: lexical and national morphological relations

This research branch is separate from the active R79 index. It does not modify the index, accept families, assign normative root spellings, determine association scores, or change the methodology. It tests *retrieval*, separate from the strict ordinary/hybrid classification described on pp. 24–29 of the methodology.

## Results (same frozen benchmark)

| Method | Strict overlap, 70 coded | Strict overlap, 104 coded |
|---|---:|---:|
| Previous R79 combined retrieval | 35 | 48 |
| + exact lexical WordNet `+` links (both lexical endpoint slots checked) | 47 | 68 |
| + national GLeMM morphology corroborated by WordNet lexical `+`/`\` link | **49** | **70** |
| Exploratory broad gloss routes (not recommended as high-priority evidence) + above | 52 | 75 |
| All ambiguous base-sense expansions (not a quality result) | 61 | 86 |

The high-priority union finds **22 additional reference families** on the 104 coded subset, not 22 new families for the index. The test is exact matching of independently coded target synset and a real documented national word in the same family. The 36 unaligned reference meanings remain outside the coded denominator; strict high-priority matches are 70/140 overall as a lower bound. The previous R79 generator and benchmark are unchanged. No reference IDs were inputs to the alternative generation, and evaluation is a separate step.

### Why the approaches differ

* Start with **exact lexical derivation pointers** from WordNet, not named ancient etymons or the previously used adjective pertainyms. The target must be a noun or verb; the lexical source slot is used, not all synonym slots. The 60,383 proposals were generated alongside low-priority gloss hypotheses in 6.21 seconds. This is a retrieval signal; national etymology and form must still be verified, and primary representation is checked first.
* A new independent national path starts from **GLeMM definition-backed morphology**, connecting a national base and derivative to OMW/OdeNet/RuWordNet synsets, then requiring an exact WordNet lexical relation (English slots explicitly checked). 38,386 such routes from all six language resources. The six resources were read in approximately 22.2 s, including dictionary mapping. This adds cred and fin beyond the previous high-priority union.
* Definition heads without sense disambiguation were tested, but not accepted as high priority. Expanding every polysemous sense produces false routes such as *arm* → *alarm*. The additional 5 strict intersections obtained with gloss rules are not a quality gain. Likewise, a phonetic projection proposal succeeding only by shared -tion is a false correspondence cue; that third approach is preserved as a failed exploratory control, not recommended for ingestion.

## Fixed precision check

`sample-receipts.json` contains exact source locators, the fixed seeds 72 (20 records per English approach) and 137 (20 per national approach), and manual judgments. They measure plausibility of the specific semantic/morphological relation, not admission of a family. Exact English lexical +: 20/20 confirmed. Unresolved verb gloss heads: only 2/20 confirmed. National morphology + pointer: 13/20 confirmed, 2/20 uncertain, 5/20 not confirmed. The last includes dictionary-sense mismatches, so even this priority tier requires exact sense checks. National unique-base definition and ambiguous-base paths yielded respectively 14/20 and 7/20 confirmed; neither is accepted automatically. These are small, illustrative random samples, not calibrated precision estimates for the entire classification problem. Actual article text and locally reconstructed source pools are not published.

## Reproduce

Use the previously pinned public sources and the R78/R79 benchmark/replay artifacts; check `source-pins.json` before running. The source directory contains the nine pinned input artifacts (including the R78 SQLite and two R79 benchmark JSON files), and the GLeMM archive is separately supplied. Original source declarations and licenses are those of upstream R18/R38/R79. Only the code, aggregate metrics, and selected source locators are committed; large dictionary exports and samples with source definitions remain local.

```
python probe.py --sources /path/to/inputs --out /path/to/results
python morphological.py --sources /path/to/inputs --out /path/to/results --glemm /path/to/GLeMM.zip
python cognate_projection.py --sources /path/to/inputs --out /path/to/results --glemm /path/to/GLeMM.zip
```

The first command freezes retrieval before benchmark reads. The second and third similarly generate their proposals before evaluating the reference. The resulting local pool SHA-256 values are in `metrics.json` for replay verification. Use `lexical_derivation` and `pointer_and_national_morph` from the generated pools as *proposals*. Never treat a missing frequency record, one directional semantic link or character similarity as proof of incomplete primary representation. A candidate of ordinary/hybrid class still requires the exact six-language evidence profile and the method's gates.
