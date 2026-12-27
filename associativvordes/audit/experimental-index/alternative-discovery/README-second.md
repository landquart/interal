# Second independent iteration: exact lexical paths and explicit modern-entry etymological quotes

This adds two retrieval channels to the independent alternative, without touching the actual family index. The earlier benchmark was frozen before this experiment; the following diagnostics of the 34 misses are **evaluation only**, not input to either generator.

## Why the first high-priority union misses 34 coded reference meanings

All 34 missed families have at least one actual English reference member in WordNet. 32/34 target synsets have a lexical `+`/`\` link in general. Yet none of the missed families have a *direct* link from the target synset to the exact documented English member. Thus merely adding a better word list will not fix the main problem: the database does not encode the relationship between the concrete derivative and the intended target meaning. Thirteen of the 34 create a potential intersection if every polysemous sense of a national GLeMM base is attached; that is an unreliable way to improve measured retrieval. Three benchmark target codes are adjectives, so the benchmark's target POS scope should be audited independently of the owner's decisions about those roots. See `diagnostic-34.json`.

## Channel 4: continuous lexical paths

Unlike the earlier direct pointers this traverses **two and three consecutive documented lexical slots** (no arbitrary transition among synonyms, no hypernym jumps). It starts with all WordNet lexical `+` and `\` links, with exact source and target slots, without reference input. The sweep took 7.101 seconds, producing 26,794 distance-two and 19,005 distance-three candidate routes. Distance two expands the earlier priority union of 70/104 to 73/104 (arm, mor and nasc). Distance three adds neur, but some longer paths go through unlike root forms, so it remains lower priority. In fixed samples of 20, distance two had 20 semantically/morphologically plausible linked chains, distance three 16, one uncertain and three false root-continuity cues. None is automatic etymological admission.

## Channel 5: direct etymological quotes in modern dictionary entries

A completely separate input: German and Russian Wiktextract snapshots, not EtymDB. Start at every modern control-language article in those snapshots, look for a directly linked etymological form immediately followed by an explicit quoted meaning, then map that quote through the edition's national dictionary (German/Russian) to a PWN synset. Exact lexical-pointers can additionally corroborate the route; unique synset mapping without pointers is an investigative lead. (A single mapping does not prove sense or word/root identity.) This saw 4,081,171 JSONL rows, of which 298,809 were modern entries with etymological links, in 111.3 seconds. Proposals: 875 quote+pointer, 15,903 unique-quote, and 130,586 ambiguous quotes. Ambiguous expansions are **not** admitted to the priority pool.

The 8 new strict benchmark intersections from quote+pointer/unique routes were checked against the exact entry etymology and quoted meaning: arm, fac, med, mor, neur, terr, scrib, vol. They support discovery, not entire chains or normative roots; the quotations are not reproduced here. Fixed samples of 20 unrelated to the reference: quote+pointer 17 confirmed and 3 not confirmed; unique quote 13 confirmed, 4 uncertain, 3 not confirmed. Examples of failure include incorrect unique translations of a polysemous German headword or a comparative cognate rather than the direct source. A published dictionary article is not enough to prove national nondistorsion or primary representation. **Unique-quote hypotheses must be individually verified.**

## Combined frozen evaluation

| Retrieval union | 70 coded (unchanged) | 104 coded |
|---|---:|---:|
| Original Astra R79 | 35 | 48 |
| First alternative priority union | 49 | 70 |
| + continuous paths + the 8 individually checked new quoted witnesses | **56** | **79** |

Only 9 additional, distinct reference matches in the last row, not 9 newly accepted families. The 79/104 is recovery on the coded benchmark, **not precision**; on the complete 140 it is a lower bound. No claim is made for all 15,903 unique quotes; this is a targeted queue with source locators. The 36 unaligned gold target meanings remain uncoded.

## Reproduction

Keep R79's frozen inputs. Source SHA256 pins for the new independent German/Russian Wiktextract snapshots are in `supplement-metrics.json`; prior WordNet/OMW/OdeNet/RuWordNet and R78/R79 pins are in `source-pins.json`. Do not redistribute raw dictionary excerpts or the local generated pools; regenerate them from the authorized snapshots. Exact source row and article etymology indexes and lexical path slots for the additional matches are recorded in the metrics file; fixed independent sample locators and judgments in `supplement-sample-receipts.json`.

```
python lexical_paths.py --sources /path/to/inputs --out /path/to/results
python modern_etym_quotes.py --sources /path/to/inputs --out /path/to/results \
   --de-wiktextract /path/to/german-wiktextract.jsonl.gz \
   --ru-wiktextract /path/to/russian-wiktextract.jsonl.gz
```

The preceding `probe.py` and `morphological.py` must already have been run in the output directory so the benchmark recomputes the prior union. Stages are retrieval only. Existing native 140 reference families and the current index branch are not edited.
