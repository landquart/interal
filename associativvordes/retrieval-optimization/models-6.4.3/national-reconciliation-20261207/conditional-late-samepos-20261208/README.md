# Stage 6.4.3: late modifiers of established English verbs and adjectives
This conditional-only package confirms ten exact dictionary readings of
verbs and adjectives already formed before a later modifier was applied.
Candidates were selected from the full verified 316-row residual. The
word-formation check keeps the established head part of speech; requires one
explicit two-part formation, a verified historical parent and matching sense;
and rejects pending protections, conflicting models and rank records. No
membership, previously applied model binding, frequency observation, existing
rank or certification changed. Primary V181 and production are unchanged.

Use both the immediately preceding conditional SQLite and residual as input.
With Python 3.13/SQLite 3.46.1 call resolve.py with --base, --queue, --output and
--audit pointing to the generated database, then queue_after.py with the
input queue, resulting audit and output queue. The page delta gives a
byte-for-byte alternative recovery. Two builds and the byte replay were
compared independently; all earlier tables were audited.

For independent extraction use the checksum-pinned English
[Wiktextract dictionary export](https://kaikki.org/dictionary/English/)
of [English Wiktionary](https://en.wiktionary.org/) and its source license.
Run scan_sources.py with --archive, --queue, --plan parents.tsv and --output
source-all.json, then make_plan.py with the exact input SQLite and input queue.
Only exact excerpt and sense identifiers are retained in the applied proofs.
