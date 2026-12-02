# Experimental family evidence audit, stage 6.4.2

The pinned registry and search universe are separate from the experimental
evidence overlay. The four original disjoint candidate layers contain
5,498,947 proposals, grouped by query, language and nine route classes with
no per-family size cap added. Nine further evidence layers contain 43,615
distinct pairs: 16,971 are additional to the original four. Each additional
pair has a reproducible machine-readable record, source path(s), reason and
exact review locators where available. One screened pair is not one resolved
lexeme or one sense. In particular even a correct historical route does not
imply an admissible current national boundary.

## Exact evidence by language

| Language | Documentary support | Exact negative locator | Insufficient | Different scope or lexicalization not granted |
|---|---:|---:|---:|---:|
| German | 114 | 0 | 29 | 0 |
| English | 14 | 0 | 33 | 1 |
| Spanish | 121 | 3 | 137 | 0 |
| French | 7 | 1 | 13 | 1 |
| Italian | 16 | 0 | 8 | 3 |
| Russian | 1 | 0 | 1 | 0 |
| Total | 273 | 4 | 221 | 5 |

All 503 counts refer to exact verified or reviewed **dictionary or article
slots**, not to distinct normative memberships. The two native agricultural
`reja` meanings and one parallel English-edition locator account for three
Spanish negatives; the separate grille homonym has not been excluded. The
other negative concerns the exact French `muséum` reading in the `mon-`
query. First-batch conclusions for existing lexeme/sense IDs, archived
compatibility findings, frequency holds, and preservation of the owner's 103
prior exact decisions are recorded separately; they are not merged with the
503 slot counts.

## Sources and limits

- Two native edition archives, six English-edition archives, pinned original
  GLeMM records, Lewis & Short, LSJ, and targeted independent historical and
  modern dictionaries were used for replay and exact review.
- An additional lookup verified that 215 of 231 supplementary historical
  witnesses contain at least one original native-edition article with the exact
  archived bytes. That does not turn a comparative, compound, or ambiguous
  historical citation into a current national correspondence.
- In 34 residual exact-source gaps, 8 documentary readings in 6 pairs were
  found. Existing normative and grammar keys were not joined with
  associative family IDs by spelling.
- The newer six-language census covers every additional pair, records the
  limits of each class and does not assume linguistic completeness based on
  word counts. The full gzip is reproducible from the reviewed overlay and
  checked source packs with `build_pair_evidence_census.py`. The receipt
  records the canonical uncompressed hash and linked study versions.
- No benchmark labels, association ratings, model assignments, representatives,
  source-frequency values or production files were changed. The SQLite is
  separate and can be replaced by rebuilding at the parent commit.

The stage remains open pending the remaining critical national-boundary
interpretation. The latest archive addendum resolves two cases documentarily,
proposes one scoped negative, and separates six unresolved readings into
three boundary questions. Do not start stage 6.4.3 until the inherited boundary
questions are resolved and the exact updated result is verified.

## Owner boundary resolution

The owner decided all six exact scopes. French **restreindre** in its limiting
sense is supported as a national `strig-` correspondence. English
**strain**, **constrain**, **constraint** in the three explicitly scoped
readings and English **murrain** in the animal-disease reading are excluded.
French **naître** is excluded because the owner specified it is **not a
derivative**. This last reason is not reinterpreted as a verdict about the
phonetic shape, applied to other French words, or used as a new broad rule.

The owner decisions are stored in a separate working-only exact-scope overlay
with the original article, lexeme, sense, archived result and receipt
preserved. The earlier provisional report above is retained as historical
provenance, not as an open review queue. No release is authorized. Remaining
candidate pairs with insufficient documentary evidence are not promoted or
silently treated as negative. This finishes the independent boundary review;
stages following 6.4.2 use the experimental working evidence, not a new
production register.
