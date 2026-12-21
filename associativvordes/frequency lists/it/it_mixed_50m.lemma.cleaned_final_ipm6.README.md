# Italian mixed-corpus frequency list — Interal

File: `it_mixed_50m.lemma.cleaned_final_ipm6.json`

- Original corpus: 50,000,000 words, 62,329 documents, six genres.
- 131,893 foreign-language source words were masked in computing this list.
- IPM denominator: 54,019,224 lexical units after the language mask and verified token-analysis corrections, before lexical filtering.
- 70,657 verified/lexically supported lemma strings; absolute observations in the cleaned list: 49,455,043.
- No arbitrary minimum frequency cutoff. Unverified observations, proper-name uses, abbreviations, and nonlexical material are excluded. Absence from the cleaned list is not proof of zero frequency.
- Format: rank -> {lemma: IPM}, rounded to six decimal places; ranked by exact count then lemma.
- SHA-256: `0569c4ba5f854a6b7b285f69061437d1e7637461a31f3827edf7b80834c910b0`
- Git blob: `26b8f534b4b039fedd51fccf94b84711aa7682ea`
- Original corpus SHA-256: `4ee838638df19e079a9cf1b86510f93ae1feb2d61375ef69c0aa121a6a18968e`

Contextual spaCy Italian model (spaCy 3.8.11, it_core_news_sm 3.8.0), model license CC BY-NC-SA 3.0. Morph-it!, Wiktionary/Wiktextract, UniMorph Italian and Apertium Italian were used for lexical validation, not as frequency sources; UDPipe Italian-ISDT was used for independent comparison. FastText language identification and langid were used for the language mask.

Blind stratified checks: 324/331 eligible observations (97.89%; Wilson 95% interval 95.70–98.97%) and 207/216 (95.83%; 209/216, 96.76%, after documented gold-label adjudications). Subsequent systematic corrections address observed error classes; this does not establish zero residual errors. Exact independence from the existing web frequency list cannot be certified without its original text inventory.

## Underlying corpus attribution

This file is an aggregate frequency table for noncommercial research, not a redistribution of source documents, transcripts or token-level annotations. The terms of the individual sources and model are not superseded by this notice. No blanket commercial-use or relicensing authorization is claimed. Original source-specific licensing and attribution remain applicable where required.

| Source | Original words | Source and license notice |
|---|---:|---|
| CircoloDossetti | 59708 | [CircoloDossetti](https://www.circolidossetti.it/wp-content/ebook/035%20La%20montagna%20dimenticata/La%20montagna%20dimenticata.%20Un%20romanzo%20e%20altro..pdf) — CC BY-NC-SA 3.0 IT, page 4 |
| GlobalVoicesIT | 1951462 | [GlobalVoicesIT](https://it.globalvoices.org/) — CC BY 3.0 site footer; reprints with outside rights excluded |
| IA_fiction | 34624 | [IA_fiction](https://archive.org/) — per-title CC BY-NC-SA or CC BY-NC (see records) |
| IA_science | 650513 | [IA_science](https://archive.org/) — per-title CC BY 4.0 or CC BY-NC-SA 4.0 |
| ISTAT | 345216 | [ISTAT](https://www.istat.it/note-legali/) — CC BY 4.0 unless otherwise indicated |
| ItaIst | 28123 | [ItaIst](https://huggingface.co/datasets/VerbACxSS/ItaIst) — MIT dataset card; underlying public documents; no blanket relicensing |
| KIParla | 3049247 | [KIParla](https://github.com/KIParla/KIParla-collection) — CC BY-NC-SA 4.0 in direct repository LICENSE |
| LiberLiber | 2858876 | [LiberLiber](https://liberliber.it/) — only original literary works marked public domain in downloaded legacy headers. Modern explicitly authorized works are separate. |
| LiberLiberModern | 344693 | [LiberLiberModern](https://liberliber.it/) — Per-record CC BY-NC-SA or author/publisher noncommercial reproduction authorization; retain notice and attribution. |
| LiberLiber_WuMing | 254788 | [LiberLiber_WuMing](https://linux.studenti.polito.it/static_resources/liberliber/biblioteca/w/wu_ming/index.htm) — Author/publisher express permission for partial or complete noncommercial reproduction with notice retained; 54 personal use condition excluded from delivered corpus |
| MOSEL_VoxPopuli | 799953 | [MOSEL_VoxPopuli](https://mt.fbk.eu/mosel/) — CC BY 4.0; VoxPopuli audio CC0 |
| MOSEL_YTC | 40672 | [MOSEL_YTC](https://huggingface.co/datasets/FBK-MT/mosel) — CC BY 4.0 dataset, underlying CC BY videos |
| PAISA | 16499127 | [PAISA](https://hdl.handle.net/20.500.12124/3) — CC BY-NC-SA 3.0 compilation; original site CC BY-SA or CC BY-NC-SA 3.0 |
| ProjectGutenberg | 5378289 | [ProjectGutenberg](https://www.gutenberg.org/) — Italian public domain for selected authors (died more than 70 years before 2026); source-specific electronic edition notices retained as provenance |
| SCP-IT | 1046037 | [SCP-IT](https://fondazionescp.wikidot.com/racconti-italiani) — CC BY-SA 3.0 |
| SIC | 22985 | [SIC](https://www.scritturacollettiva.org/racconti.html) — CC BY-NC-SA 2.5 IT |
| WikipediaTalkIT | 2500868 | [WikipediaTalkIT](https://it.wikipedia.org/wiki/Wikipedia:Oracolo) — CC BY-SA 4.0; revision history attribution |
| YODAS3_IT | 5965240 | [YODAS3_IT](https://huggingface.co/datasets/espnet/yodas3.1) — CC BY 4.0 dataset; underlying Creative Commons YouTube recordings |
| YouTubeCommons | 144888 | [YouTubeCommons](https://huggingface.co/datasets/PleIAs/YouTube-Commons) — CC BY 4.0 dataset, CC BY video and channel attribution |
| itwiki | 1300057 | [itwiki](https://huggingface.co/datasets/OpenLLM-France/wikimedia) — CC BY-SA 4.0, individual page history and attribution |
| itwikibooks | 3614493 | [itwikibooks](https://it.wikibooks.org/) — CC BY-SA 4.0 |
| itwikinews | 448539 | [itwikinews](https://it.wikinews.org/) — CC BY 2.5/4.0 depending on publication/revision date; default changed 2025-01-30; check earlier material in page history |
| itwikiversity | 1861649 | [itwikiversity](https://it.wikiversity.org/) — CC BY-SA 4.0 |
| itwikivoyage | 799953 | [itwikivoyage](https://it.wikivoyage.org/) — CC BY-SA 4.0 |

The association index and its frequency-source configuration are not modified by adding this file.
