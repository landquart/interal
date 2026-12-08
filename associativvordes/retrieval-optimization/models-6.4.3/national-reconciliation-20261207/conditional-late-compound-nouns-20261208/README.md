# Stage 6.4.3: two conditional English compound passes
Twelve exact source readings of independently established full nouns have
documented formation: two in batch9, ten in batch10. The shared rule is
attachment outside the existing head, not generic inheritance across prefixes.
Each decision has an exact membership, source article line, dictionary sense,
historical formative and an interpretation. Eleven additional proposals remain
open where old rank placements differ. No change was made to confirmed
membership, current bindings, frequency observations, ranks, or primary V181.

The source is the [English Wiktextract dictionary export](https://kaikki.org/dictionary/English/)
of [English Wiktionary](https://en.wiktionary.org/). The original entries and
license are available there. Only scoped evidence excerpts are included.
The original pinned source edition checksum is recorded in scan_sources.py.

For independent replay, start with the verified conditional SQLite
6a3ecf289b93fca8e26390b097f245a44bb97ba52ab813daa4036f2ff5f98ab0 and the previous
package's 339-row final-remaining.jsonl.gz. Use Python 3.13/SQLite 3.46.1.
Within batch9, call resolve.py with --base, --queue, --output and --audit
(the latter uses the generated output) and then queue_after.py with the
input queue, resulting audit JSON and output queue. Repeat with batch10
using batch9's output and intermediate queue. The page deltas are alternative
byte-for-byte replays in the same order, not separate decisions. The supplied
remaining queue is only after batch10. The receipts distinguish database and
queue hashes, and the audits compare all pre-existing tables.

Optional source re-extraction: for both batches run scan_sources.py against the
same original 339-row source queue and the included parents.tsv, producing a
local source-all.json. In that directory's make_plan.py pass that batch's exact
input SQLite and exact input queue as positional arguments. The extraction and
review do not infer different readings from similar-looking forms.
