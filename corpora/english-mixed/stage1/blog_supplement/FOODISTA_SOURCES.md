# Foodista editorial blog supplement (Interal English corpus, Stage 1)

- [Publisher's terms](https://www.foodista.com/terms): Foodista content permits reuse/adaptation under CC Attribution; attribute Foodista and the credited writer, preserve links and note extraction. This does not clear rights to third-party material. The [publisher's own historical post](https://www.foodista.com/blog/2009/02/15/flickr-creative-commons) confirms that the editorial blog itself used an attribution licence. The [upstream archive](https://huggingface.co/datasets/common-pile/foodista/tree/f84290688956bdb64c90e44636fda1c02f286849) identifies CC BY 3.0 per record.
- Common Pile's processed version appends comments to the editorial text; its text is **not** used. Its metadata is matched to the raw publisher HTML archive by canonical URL, named byline, date and title. The only copied text is the single original Drupal article body; comments, metadata, sidebar, media, links/navigation and page shell are excluded. Paragraph/list boundaries retained. No separate recipe database.
- Restrict to original editorial/blog bylines, no known outside cookbook/recipe reuse, adverts, third-party excerpts, recipe sections, roundups, affiliate promotion, listings or teasers. Exact dedup by normalized body and canonical document URL. Country left unknown.
- This is a supplemental culinary subset, not a representative sample of all English food blogs. Strong selection leaves gaps; hidden syndication and subtle ads are not provably absent. Do not copy the archives into git.
- Download pinned chunks `raw/documents/00000_foodista.jsonl.gz`, `raw/documents/00001_foodista.jsonl.gz` (local `foodista-html-0.jsonl.gz`, `foodista-html-1.jsonl.gz`), and processed metadata chunks `v0/documents/00000_foodista.jsonl.gz`, `v0/documents/00001_foodista.jsonl.gz` (local `foodista-0.jsonl.gz`, `foodista-1.jsonl.gz`). Confirm matching SHA-256 from the Git LFS pointers. Run Python 3.12 with lxml and zstandard:
```sh
python build_foodista.py foodista.candidates.jsonl.zst foodista-html-0.jsonl.gz --metadata foodista-{0,1}.jsonl.gz
zstd -qt foodista.candidates.jsonl.zst
```
