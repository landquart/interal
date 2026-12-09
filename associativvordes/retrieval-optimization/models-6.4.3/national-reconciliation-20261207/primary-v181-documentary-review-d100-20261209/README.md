# Isolated new-formation handoff for 11 exact V181 readings (D100)

This package applies the national task's distinction between classifying an external candidate and admitting it. It materializes **three formation proposals for 11 exact reading keys** in a standalone SQLite sidecar with only two evidence tables. The frozen experiment registry is opened read-only. The keys prefixed candidate: are fingerprints for this handoff, not canonical or experimental index model IDs. The main and conditional index projections are not edited. No new members, model IDs or frequency/rank values are written to either index.

| Formation proposal | Exact keys | Evidence boundary |
|---|---:|---|
| Latin *stabulum* via the place-noun formative *-bulum* | 8 EN | Preserve both *stablemate* meanings; the rail and reversative verbal readings have independent inflected/action forms but not verified bare-form citations. The equine, railway and organizational developments do not establish an adjective *stabilis* route. |
| Latin *praeponere → praepositio*, German *Präposition* | 2 DE | Same historical borrowed head; the two exact grammatical readings stay separate. DLEX maximum is a common head ceiling, not two sense frequencies. |
| Positive *infringere → infract* (verb) *→ infractible* | 1 EN | Original Century, printed p.3089 col.3, derives the adjective from transitive *infract¹* and *-ible*. This is not the opposite privative adjective *infract²* represented by the existing registry entry. |

The script validates every full existing archive key and frozen registry payload; verifies exact foreign keys and integrity; and preserves all residual status gates. Independent reviewers checked the two verbal *stabulum* boundaries and the *Präposition* primary-source route. This is formation evidence staging, not proof of admission under the membership and undeformed-form criteria. Documentary accepted count stays **499/551**, with **52 open**.

New primary printed witnesses for *companionate* and *extraordinär* appear in new-holds.json without selecting or replacing either unresolved reading. The 1924 Knight article describes an existing form of lawful marriage, not a proposal for no mutual legal obligations. Ernout–Meillet explicitly supports the Latin phrase origin, but the competing analysis remains documented; the unread ThLL scans are not counted as evidence.

Two independent materializations of the SQLite sidecar are byte-identical (SHA-256 34c1f274a375f813bc4540590424001d97eec1a7afd5b148b62a292e3da5cc32), as are the export JSON files (SHA-256 bebb2c638b5b0deffc29c91122aad839d763eee4c20ea50e98b8eaaf1f2803da). The 270 targeted tests passed. To reproduce, rename pinned inputs from earlier packets into the checkpoint directory: D86 model-authority-queue.json → authority.json; D88 scope-evidence.json → d88.json; D89 evidence.json → d89.json; D93 receipt.json → d93.json; D94 dlex-case-bounds.json → d94de.json; D95 documentary.json → d95.json. Then run:

`python -B handoff.py --checkpoint INPUT_DIR --registry FROZEN_REGISTRY_SQLITE --output HANDOFF_JSON --db SEPARATE_DRAFT_SQLITE`
