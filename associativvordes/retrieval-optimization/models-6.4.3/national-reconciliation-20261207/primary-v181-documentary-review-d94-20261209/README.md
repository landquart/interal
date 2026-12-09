# V181 multi-source frequency bounds and original BNC exclusions (D94)

From the locked V181 residual manifest, one scan per approved source checks eight EN/DE lists for **23 spellings across 31 exact scopes**. Each source passes the pinned checksum and row count. The profile keeps separate exact keys even when spellings coincide; it does not sum those keys, transfer a spelling count to a meaning, or turn an incomplete-list miss into zero. Finite spelling ceilings for English *precognition* (F ≤ 2.513268) and *illiberal* (F ≤ 3.360026), for example, are not evidence of admission or equivalent senses. The four German spellings are still unbounded overall: coverage/cutoff is incomplete or there is unresolved case normalization. No German alias was promoted.

The locked BNC spellings below contain positively identified tokens that cannot belong to the exact meanings under evaluation. The batch validates the original XML positions, reproduces the legacy contributors and then subtracts only positively excluded tokens. Two disjoint document-control sets and actual syntax, not the tags alone, are used. The remainder is rounded up to six decimals and every unmatched, ambiguous or isolated occurrence remains possible.

| Scope | Locked spelling tokens | Positive exclusions | BNC IPM upper | Four-source F upper, conditional |
|---|---:|---:|---:|---:|
| aftermarket, transitive verb | 11 | 8 nouns or noun modifiers | 0.031317 | 4.864741 |
| stade, six common-noun scopes, shared ceiling | 15 | 5 unequivocal foreign proper-name uses | 0.104389 | 3.105209 |
| undercurrent, intransitive verb | 108 | 62 unambiguously nominal contexts | 0.480187 | 7.032510 |

The *aftermarket* mixed-tag token is withheld; separately aligned publications of syndicated text are separate tokens in the locked corpus. Five aligned Hastings uses of *stade* (including a lowercase token) are not treated as either exclusions or a positive exact sense floor. Two isolated *undercurrents* tokens, even though tagged as nouns, are withheld. These ceilings do not establish absence, resolve the model, select a representative, prove a strict ranking prune, or change any canonical record. **499 of 551 historical residual keys remain documented; 52 remain open.**

Reproduce with:
1. `python -B replay_spelling.py --frontier D86_EXPANDED_FRONTIER --code FROZEN_STAGE643_ENGINE --source-lock LOCK --source-root LIST_DIR --output SPELLING_JSON`
2. `python -B replay_bnc_pos_exclusion.py --raw LOCKED_BNC_INPUTS --code FROZEN_STAGE643_ENGINE --source-lock LOCK --source-root LIST_DIR --sensitivity SPELLING_JSON --manifest pos-manifest.json --output OUT_JSON`

Both pairs of outputs match byte for byte. SHA-256: spelling `08d7842ea8417d855fdefee04abc0e39d7cb9b994ca2cc0a0ab16f851196ab3a`; context-reconciled bounds `40ef0cb50163cd97abb3bf82f6ee6f465f6aebef96ec71daaccf8876cd712206`. The latter contains exact loci and checksums, not corpus quotations.

## Original German spelling check

The official DLEX v2 ZIP member `dlex/data/lem.tsv` was reconstructed by range, CRC- and SHA-verified, and independently reviewed. Its only exact casefold match for Datei/Dateien is capitalized *Datei* at line 7032 (1,017 occurrences, raw 8.31405533892459 IPM); it reproduces the normalized approved row at rank 5778. The DLEX-only spelling upper is 8.314056 IPM. The original *Präposition* similarly reproduces its normalized DLEX row (73 occurrences, upper 0.596781 IPM shared across readings). This does not close the aliases in other corpora or establish POS- or sense-specific frequencies. The overall F envelope for Datei remains [0,100]. The reviewer independently checked the original member and row digest. Two local outputs match (SHA-256 `eda20d8eb4724a3498b472a779135df54e546183221aea419339eac1c953bb3f`).

Run the pinned engine script `extract_stage643_dlex_lemma_member.py --out LEMMA_TSV`, then `python -B replay_datei_dlex.py --lemma LEMMA_TSV --code FROZEN_STAGE643_ENGINE --source-lock LOCK --source-root LIST_DIR --spelling SPELLING_JSON --output OUT_JSON`.
