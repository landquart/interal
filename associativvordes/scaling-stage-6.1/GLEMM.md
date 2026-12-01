# Raw GLeMM ingest

The exact owner-supplied GLeMM archive was recovered and verified against its historical SHA-256 pin. All twelve native streams were indexed, including definitions and pairs. Keep source-native raw lines, source IDs, offsets and POS. The archive is CC-BY-4.0 as declared in its source lock. See glemm-receipt.json.

Run (Python 3.11+):

    python associativvordes/scaling-stage-6.1/glemm_index.py GLeMM-2.0-39502017.zip glemm.sqlite glemm-report.json

Repeat the same command to resume. The stronger repeat audits every byte and normalized lookup field against the original native stream. The SQLite database is reproducible and is not checked into Git; retain exact input bytes. No relation direction, sense identity, accepted membership, or independent linguistic metric is inferred by this importer. This adds a measured raw-source pre-indexing component, not a complete 1% experiment. The archive replay CI is isolated from production. GLeMM raw ingestion was tested locally, not in hosted CI.
