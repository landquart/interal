# Stage 6.4.3: reproduce the complete approved English BNC list

First replay the historical spelling-table cleanup on the original
BNC bnc-clean2.tsv. The intermediate is byte-identical to the
historical spelling frequency file (105,936 rows). Then run the
historical lemmatize_en_spacy.py on that intermediate, with
spaCy 3.8.11 and the official checksum-pinned en_core_web_sm 3.8.0
model. Two independent executions reproduced exactly the full approved
79,804-row English BNC lemma file.

The historical script tags each listed wordform in isolation, using
only its first token. This reproduces the publisher-independent
project derivative as it exists, not a new annotation of BNC sentences;
it does not prove that the historical assignments are context-aware
or that these counts belong to a specific lexeme or sense.
No canonical frequency, rank, or membership was changed.
