# D225: three exact positive German lexical lower intervals

This is a frequency-only patch, not a representative certification. The
approved producer uses positive, exact-identity evidence to mark a lexical
interval typed while additionally keeping sense_IPM_certified false.
See automatic_frequency.py:86–111, recover_dlex_tagged_lemma_frequency.py
and bind_reviewed_unique_pos_lexical_profiles.py in the methodology code.

The complete public dlexDB Zenodo release 15264903 original lem.tsv and
typposlem.tsv members were independently read and reconciled, including
the force-checked uncompressed hashes and full counts. Both complete frozen
Kaikki German dictionary editions were scanned for whole lexical identities,
only selected case/POS bin evidence is recorded.

- Direktive (scope 9966): 308 unambiguous Direktiven/DIREKTIVEN noun tokens
  are eligible from 482 original case-specific NN tokens. The 174 apparent
  singular tokens are not used in the lower because the surface Direktive
  overlaps a form of the different noun Direktiv. The alternative adjective
  form direktive is not part of this noun.
- Transporteur (9260): 24 case/lemma typed noun tokens, one historical
  lexical entry. No sense-specific point.
- Rekonstruktion (11296): 583 case/lemma typed noun tokens. The three
  related definitions are recorded under one historically French-borrowed
  noun. Nothing says 583 uses of only the admitted general sense.

The three rounded-down lower IPMs are 2.517924, 0.196201 and 4.766071;
every existing upper is unchanged, every other source is unchanged, and
all lexical_point_ipm and sense point fields stay unset. Both rank projections
remain pending; separate proof of exact archive competition is required.

Replay from this directory:
 python lemma_stream.py > rebuilt-lemma.json
 python pos_stream.py > rebuilt-pos.json
 python heads.py german-en.gz german-native.gz > rebuilt-native.json
 cmp native-lemma.json rebuilt-lemma.json
 cmp native-pos.json rebuilt-pos.json
 cmp native-heads-with-roles.json rebuilt-native.json
 python typed_receipt.py D224.sqlite > rebuilt-proof.json
 cmp D225-proof.json rebuilt-proof.json
 python apply.py D224.sqlite d224-parent.json D225-proof.json D225.sqlite receipt.json
