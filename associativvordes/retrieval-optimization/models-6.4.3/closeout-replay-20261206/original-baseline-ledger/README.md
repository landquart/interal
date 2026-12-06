# Original baseline evidence ledger

This lossless XZ copy contains all 670 original ordered SQLite event payloads, with original sequence IDs. It is an archival provenance file, not a second model batch. The current ranking/index does not score any record twice. Rejoin the part files in filename order, then decompress the result.

- Exact reconstructed historical SQLite: `d1ed30d8945b064d2f6ce25c4de66bb0a7ab4f3c9294877fdfb6d64fd994bbaf`.
- XZ archive SHA-256: `77cca5eabdf5af385c3a0eca95835f5d520a0ce7cdb8c0092649eb4ed7eb7d36`.
- Decompressed JSONL SHA-256: `a116e2fbe173e59295890be1ad58d3227c70cce1d19d201e9c0973a83f049bf6`.
- Original independently produced gzip ledger SHA-256: `a0e05d5e0fcde1dc61b834745c796b70b31a6faffc5cd4c63e84bf2a08cafe55`.

Use the reconstruction guide and comparison program to rebuild the original database and check the latest scope/model identities, evidence, frequency narrowing and protected records. The SQLite runtime version matters for byte-for-byte reconstruction.
