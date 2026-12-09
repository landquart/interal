# Stage 6.4.3 / V181 D115: exact genre-spelling coverage and ranking threshold

The explicitly tested BNC set is anime, animes, animé and animés, with case,
NFC accents, XML entity normalization and frozen lookup preimages. None
occurs in the complete legacy unigram stream (109,083 rows) or in the checked
word tokens of the 4,049 official XML documents. The matching approved
snapshot has no corresponding row. This is a zero upper for the audited
spelling set in that source, not a zero inferred from a missing lookup.
An independent reviewer confirmed that extension beyond these spellings and
preimages would need its own closure proof. No global or sense IPM is set.

Both original FrequencyWords releases were replayed to their pinned full
historical hashes. Taking all matching source contributors, including the
few accented rows later filtered from the released cleaned table, gives
conservative subtitle upper IPMs 0.540438 (2016) and 0.661484 (2018). The lone
visible web row is 4.033048, but its rank/truncation and alias closure do not
prove the web union upper, so the web remains unbounded.

For the named-spelling scenario, conditional F upper with web unbounded
is 36.08197524439829. With a *proved* web IPM upper of at most 13.267631,
it would be strictly below the verified lexeme-level lower F of
animation (18.27309786521749). A point check at the visible web number is
illustrative only. No strict dominance, no rank or frequency write, and no
elevation of the adjacent unrestricted English reading. All evidence
remains conditional on admission and exact scope.

Two replays matched byte for byte. Relevant spellings are corroborated by
https://www.collinsdictionary.com/us/dictionary/english/anime and
https://www.dictionary.com/browse/anime. Output SHA-256:
`4e5963fb85c460502962cc8ea2d03a16a884212773ef9a740e012114e0cb94f9`.
