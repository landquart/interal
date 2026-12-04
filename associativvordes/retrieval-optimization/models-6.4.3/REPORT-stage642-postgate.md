# Stage 6.4.2 post-Gate v2 development handoff

The exact review packet records 28 development admissions. Twenty-six corroborate the same archive identity in the branch's earlier 88-member packet. The combined replay preserves those prior memberships and adds two unique scopes, German `Laborant` in the occupational sense and Russian `карнивор` under the owner's exact singular animal-noun decision. The combined handoff has 1,976 active experimental memberships and 91 normative working memberships. All 1,322 intake dispositions are available through `stage642_current_intake_disposition_v4`.

The combined crosswalk links reviewed positive readings in 306 of the 423 prior-held pairs. Nine further pairs carry exact owner exclusions. This leaves 108 pairs with open decisions. Four boundary cases retain their scoped holds. `режим` and `режимный` require an authorized `reg → реж` correspondence. An El Salvador court transcription connects `panero` with selling bread in context, while both recovered articles document other meanings and the occupational reading remains ambiguous. The masculine appliance reading of `panificador` is subject to the owner's dictionary requirement. The appliance attested by Moulinex is feminine `panificadora`. The previously accepted baker reading remains active. Details and documentary references are in `stage642-postgate-delta.json.gz`.

## Independent source review

The private evidence ledger preserves all 1,615 identities over 850 groups against the original checkpoint. It records 466 scopes with literal archived glosses and a populated etymology field, which can include a source's explicit unknown markers, 22 with literal glosses and an empty etymology field, 859 with original articles pending exact reading alignment, and 268 without a recovered article or locator. These figures describe source coverage. The independent evidence ledger remains local. The experimental overlay applies zero independent verdicts and the review criteria stay frozen.

The separately published independent packet at `5156c4945442f457f2f3695b4e0ef56013a69255` has 1,190 documented admissions and 425 holds. Its 1,615 identities and archive glosses match the checkpoint. The local independent follow-up records 32 individual documentary checks, corroborates 30 published admissions and resolves the two German `rat` holds with Duden evidence. Its total is 1,192 documented admissions and 423 holds. The detailed records from this follow-up stay in the local independent ledger.

The local intake ledger preserves the 206 original pair identities, previous dispositions, source checksums and candidate slots. The original German, Russian and Spanish Wiktextract dumps re-open at least one original article for every pair. The Spanish `es-native.gz` matches SHA-256 `206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1`.

## Reproducibility and consumers

Inputs are pinned to commit `31b1a859cdfc0437c2e8614237b77efbd14ff737`. The library checkpoint archive has SHA-256 `507c3c9674a4b08071ea33c1eaafb51e12a5622d3ce3c125b13b6c9addc659f4`. It contains the Gate v2 exports and logs. A local replay from the original owner database and published deltas re-created all 1,886 handoff payloads, 281 queue payloads and 423 crosswalk payloads exactly. The rebuilt SQLite on Windows uses SHA-256 `ed8ec6881aaf6f24fce0c6be4e81a7a78fe43af8858568194e6b0b7f66dfef79`. The original Gate v2 SQLite pin is `014c7da91e162142ffacd5193363ad4853cdbaf44a5162936ca632289be3aa97`.

From this directory, unpack the frozen intake bundle and apply the reviewed patch to an independent output:

```sh
python unpack_stage642_intake_bundle.py
python apply_stage642_boundary_and_intake.py \
  --base /path/to/gate-v2.sqlite --output /path/to/gate-v3.sqlite \
  --handoff /path/to/handoff-643 \
  --de /path/to/german-wiktextract.gz --ru /path/to/russian-wiktextract.gz \
  --es /path/to/es-native.gz \
  --owner recovery-inputs/scoped-owner-decisions.jsonl.gz
python -m unittest -v test_stage642_intake_final test_stage642_gate_v2 test_stage642_postgate
python replay_stage642_combined_review.py --base /path/to/gate-v2.sqlite \
  --output /path/to/combined.sqlite --handoff /path/to/combined-handoff-643
```

`replay_stage642_gate_checkpoint.py --logical-replay` reproduces the checkpoint payloads on a different SQLite build from the locked `effective-index.sqlite` in the owner-batch archive, the extracted library checkpoint and the Git journals. Two independent post-Gate applications on the recovered Windows base produce SHA-256 `2ee9c9564a8720e284c76b065b9983e7cc19a7168d4c4f817d5651df097490ee`.

Two combined builds from that same base produce SHA-256 `8d5a0e14754f7a80f502ac6de5bb632ba55a077d3c107a71b388239c7ee1c663`. The existing 1,974 experimental payloads survive byte-for-byte, and SQLite quick and foreign-key checks pass. The original owner decisions and prior intake payloads remain available.

Use the combined exact membership and source-link ledgers for 6.4.3. Both development packets retain existing archive lexeme and sense IDs and expose affected archive model IDs. The new memberships' model and frequency fields remain unassessed. The original Gate v2 snapshot remains the rollback point. Production was unchanged. Stage 6.4.2 remains open.
