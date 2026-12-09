# V181 documentary source boundaries and German count recovery (D95)

Nine exact residual scope keys were checked in parallel. Historical wikitext revisions confirm that the archived group-action *effective*, political/economic *illiberal*, physics *instability*, and legal-historical *companionate* limitations are at source, not introduced by the index extraction. The receipt makes adjacent revisions, exact keys, and citation/sense boundaries reviewable; no archived gloss is overwritten.

Source distinctions are preserved for both German *Präposition* scopes, the two non-nautical *stade* homonyms (chief town and cloth), and the bell-rope *sally* sense. The Dutch/Renaissance English direct parallel establishes the translated locus, not which competing Dutch lexical reading it represents. The possible Latin *status* route is not assigned. In the read-only existing *status* candidate pool, all three current lower F bounds are 0 and no representative is certified; the D94 common-spelling F ceiling after proper-name exclusions therefore does not prove a strict dominance result under the conditional route. No semantic reading is counted as another word or imported into the wrong scope.

A disjoint German frequency replay reverses the published Leipzig-adaptation rounding for **356,443 rows**. Exactly one denominator in the minimal one-token interval (6,434,696–6,434,737) exhaustively reproduces the six-decimal table and has a sum of reconstructed counts equal to itself, with gcd 1: **6,434,732**. The preimage is an exact count fingerprint of the adaptation, not upstream release provenance. Normalized *datei* yields 404 counts; *präpositionen* yields two counts and lowercase singular *präposition* is absent from that adaptation. No inflection, casing or POS/sense identity is established by this. The public Leipzig endpoint returned 104 selectable corpora, eight German, with no matching published token/type total. This is a bounded negative check, not proof that no historical edition or derived subset exists. The original repository import merely added the ready JSON with no per-release metadata; no new frequency floor or cap was applied.

The national documentary count stays **499/551**, with **52 open**. No model admission, membership, formula, rank or representative changes. Local targeted tests: 270 passed. Reproduced hashes (two identical runs for each):
- Documentary receipt SHA-256: 444471f14ecf6d9a773b12bfae0f71f60e2436efd98bce2dccfde299487e4f6c
- Leipzig count receipt SHA-256: d27c7e8c3cfc5787b1bb8b6d3bde73aea4e2dffa4a0db30177d12b83ce8a1e1c

Reproduce:
1. `python -B fetch_pinned_revisions.py manifest.json API_DIR`
2. `python -B replay_documentary.py --api-source API_DIR --frontier D86_EXPANDED_FRONTIER --manifest manifest.json --output OUT_JSON`
3. `python -B replay_leipzig_counts.py APPROVED_DE_ADAPTATION_JSON OUT_JSON`
