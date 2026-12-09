# Independent original-frequency recovery, 2026-12-09

Status: partial canonical recovery. All 22 available original frequency inputs were independently scanned, with SHA-256 verification before parsing. The target set is the union of the archived V163 target list, the frequency-evidence target plan, and exact target heads in six source-locked dictionary artifacts. This is not a replacement for the V181 canonical census.

Results: 7,191 distinct language/spelling pairs; 52,071,253 source rows scanned; 26,331 target/source queries; 20,650 exact-spelling matches; 29,442 retained original frequency rows (including separately retained casefold matches); 5,040 source-native IPM rows. 708 LIFCACH rows were independently checked against the publisher denominator; all agree with printed precision.

Source-native IPM export SHA-256: 3cfc48fe73eca91365e22490e71a5dd8f9ba62eadbac5a575dff4ad7cb37548a.

No canonical lexical or sense frequency was imputed. No family, model, representative, scoring, or production record was changed. The original Leipzig source edition and exact V181 database (SHA-256 79d722a6206626f1e1b0ede9cea15f09fe8540ab27a557366f1b5e65b088a0ff) are still required. Count-only exports remain as evidence unless an appropriate denominator and lexical scope are verified. Source-native annotations are not gold sense counts.

Verification: existing reconstruction unit tests 11/11; all 22 recovered report hashes, source pins, census counts, target hash and IPM TSV hash checked; archive integrity checked. Reproduction requires the artifact ZIPs named github-actions-artifact-ID.zip. Use a fresh output directory and Python 3.11/3.12 with libarchive.

```sh
python recover.py /path/to/models-6.4.3 /path/to/artifacts /path/to/fresh-results
python export_native_ipm.py /path/to/fresh-results
```

Compare the generated receipt to verified-receipt.json by parsed JSON equality. The complete local recovery ZIP was 484746 bytes, SHA-256 88ac73437a6c9bc5afa7e16991d5544b1d6e00ce6499e41cd5ede130417cafa7. The published replay has additional fresh-output and input-lock checks; the locally validated scan was resumed from independently generated source reports.
