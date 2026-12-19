# Spanish FineWeb2 · Stage 4 checkpoints

Stage 4 is **in progress**. Scope: contextual morphology (Stanza 1.10.1 / Spanish models 1.10.0, Torch 2.8.0+cpu). No frequency aggregation or Stage 5 processing.

As checked at 21:25 UTC on 19 December 2026: 3,853 of 12,216 blocks, 164,815 of 518,404 documents, 81,089,352 of 257,114,947 source-count words; no uncovered nonempty spans in verified blocks. This is a count of checked blocks, not a final publication.

| Archive | Inclusive zero-based blocks | SHA-256 |
| --- | --- | --- |
| Interal_ES_Stage4_verified_02031-02574-544.zip | 2031–2574 | db810a5be22a91362de8b3cabb1ea1cd3940f645debc6a39a0d2d1bd1f8dd3e4 |
| Interal_ES_Stage4_verified_02575-03054-480.zip | 2575–3054 | 7f81ba84e042807a0577d96e321547469d3918ae5d66404f97ef8c4276b57d99 |
| Interal_ES_Stage4_verified_03055-03572-518.zip | 3055–3572 | 06cbcd464be31f2f42ad10c1c249840180711816042ac0ee9e6bddbe68dd9981 |

The reassemblable archives are now stored as binary parts in [stage4-archives](stage4-archives/). Six verified ranges cover every block from 0 through 3941 (3,942 blocks). Each range has its own instructions and checksum. Additional blocks are still being processed. The archive data schema contains document IDs, token offsets, alternate forms, lemmas, POS and features; it does not contain the cleaned source documents. Use the clean corpus parts referenced by the stage 4 runner to reconstruct exact matching forms. Source: [FineWeb2](https://huggingface.co/datasets/HuggingFaceFW/fineweb-2), snapshot `af9c13333eb981300149d5ca60a8e9d659b276b9`; see [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/) and [Common Crawl terms](https://commoncrawl.org/terms-of-use).
