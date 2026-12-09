# D151: recovered documentary review sidecar

Parent D150: 69efd4298680c6bb69e89ad299a419fc58057f98.

The portable research sidecar contains exactly 551 original V181 scope identities: 505 prior documentary proofs and 46 unresolved canonical scopes. All 46 frozen dictionary records were recovered, including the two previously missing German entries from artifact 16079637767. All sense glosses match the archived queue. The earlier full SQLite registry matches all 356 D86 scope-model inventory references (188 distinct models) by payload digest. This does not establish that the earlier database equals the latest canonical database.

Research routing: 12 scopes with proposed new historical model routes (stabulum 8, praecognitio 2, praepositio 2); 2 documented existing-model routes (autoactivate and biocontainment); 2 additional existing-model routes held for exact sense (autoactivation and autotransporter). No new canonical admissions, typed IPM, rankings, or representative selections. All 46 remain open for canonical resolution.

Portable output: Interal_D151_verified_review.zip
SHA-256: 24b6f4a0a0d517dc7f14eea45cd0b184f3c4b889f31e7967dd4941e499f8c9ca
Bytes: 885926
Includes ledger.jsonl, models.jsonl, source-lock.json, manifest.json, report.json, build.py, review.sqlite.
Rebuild: python build.py . rebuilt.sqlite
SQLite SHA-256: a187553c5139e3c92266bdbb3c59b072b4e8c73f4a1d43cdfa1716f4974abec4
Manifest SHA-256: 488b74a4b833584af1fa7f79f64f4a1eed9f621b4a5e1e7e362e88843ad9eb45
Two builds byte-identical; SQLite integrity and foreign-key checks passed; mutated ledger digest, duplicate scope identity, and altered model payload rejected. Archive delivered separately, not stored by this commit.

## Input locks
- github-actions-artifact-16311874928.zip: 15b67709b339b7838f43d1d1dca030546f4c0a73dbbf2d130ef67a79a95c1971
- Interal_D150_verified_recovery.zip: 9b4f05c8d98ae56b3515ab76295ad891969649ef1e394b47c516e0a9e00b0026
- github-actions-artifact-16079637767.zip: 8611a3e051dc2720349a77385cd619e018a780fcc6761ce8e44f7183ea579733
- Interal_V181_replay.zip: 85f9bfb4a0e7180c2e6cfd1daf3b543bf8326b39923f526ed79e30e7c0c649e7
- Earlier result-less/index.sqlite: 9d4537822f604fdc66ac9a7179bdb4eef25dbeb144fd812c665040f859de9d98

Remaining blockers: exact V179 parent of V180 page delta not available, V196/V197 full replay packages unavailable. This is a separate documentary sidecar, not the completed stage 6.4.3 or a production update.