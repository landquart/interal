# Checkpoint D390N: targeted exact-scope source evidence

Seven source-level findings checked against the exact D390N repository census. This is a read-only supplement, not the next index database. The attestation of an exact meaning does not prove a family assignment. The findings leave all seven rows open and do not change the lexicon, protected decisions, frequencies, representatives, or either set of rank projections.

For the three English *stade* scopes: [NED 1919](https://wehd.com/88/Stade1.html) treats the journey and disease meanings as English *stadium* reflexes. The [Académie française](https://dictionnaire-academie.fr/article/A9S2750) and [EWA VIII, col. 941](https://ewa.saw-leipzig.de/articles/136750/en) differ on the earliest Greek root. The [Canadian terminological source, p. 97](https://publications.gc.ca/collections/collection_2014/tpsgc-pwgsc/S52-2-209-1992.pdf#page=97) independently confirms the glacial sense, but the International Commission on Stratigraphy calls the French route likely, not certain.

For *Mirakelfrucht*: the identified species belongs to [Sapotaceae according to Kew](https://powo.science.kew.org/taxon/urn:lsid:ipni.org:Names:789924-1/general-information); the frozen gloss's incompatible hypernym is left unchanged.

`check.py` opens the immutable SQLite from artifact 16484842346 of run 48709748402. It checks its physical SHA-256 and integrity, exact census IDs, source keys, and preserved scope states. The seven read-only results are in `verified.json`. Both a local duplicate replay and this supplement's CI check compare the entire evidence receipt byte for byte. The result remains 33 English and 7 German unresolved scopes.
