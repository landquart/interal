# Stage 6.4.2 recovery continuation (2026-12-04)

Baseline: f398cf5d12a5addd9c927e74cc406c843e802663; frozen SQLite 2fa49180f559a4cf3f2dbf710b39853895981cb18a3f573bd02071d965e907d3. All five prior integration steps reproduced byte-for-byte before changes.

Three new deterministic applications: 25 cross-edition source readings of 15 existing heads; eight new scoped derivational readings and one scoped exclusion; four finite-gap admissions and two exact links to existing memberships. The 423 prior-held intake pairs have a complete audited crosswalk (56 exact article/scope links, 166 prior decisions requiring reading-level reconciliation, 195 known development scopes requiring review, six insufficient alignment). No automatic word-wide promotion. All 1,831 prior active payloads preserved byte-for-byte, 1,868 active experimental memberships, 1,959 working memberships including the unchanged original 91. All 1,322 intake dispositions preserved. Global canonical IDs and model/frequency assignments not invented.

Output SQLite SHA-256: 71957f11162f674b73d3b86dcaba6588da91df1ea173fb27b7c93e5588cc9c26. Each of the three applications was replayed independently with the identical output hash. SQLite quick_check and foreign_key_check passed. 25 pre-existing unit tests passed. GitHub commits: 7615f169, 53821a60, e2afd119, 37041a7d, 48b9fd05, 8389b3d9. CI for 37041a7d completed successfully.

Replay from the frozen baseline (use separate output databases):

```sh
python reconcile_stage642_cross_edition.py --base final.sqlite --out cross.sqlite --capture stage642-intake-supplemental-sources.jsonl.gz --packet ORIGINAL_INTAKE --handoff cross-handoff
python reconcile_stage642_remaining.py --base cross.sqlite --out remaining.sqlite --capture stage642-intake-supplemental-sources.jsonl.gz --packet ORIGINAL_INTAKE --handoff remaining-handoff
python reconcile_stage642_finite_gaps.py --base remaining.sqlite --out finite.sqlite --packet finite-source-gap-decisions-34.jsonl.gz --source target-records.jsonl.gz --handoff finite-handoff
```

Inputs: Interal_6.4.2_recovered_intake_adjudication_20261204.tar.xz (original intake), Interal_6.4.2_recovered_intake_sources_20261204.zip (supplementary capture), Interal_6.4_batch_review.zip (ling64/current-source/target-records.jsonl.gz), repository evidence-6.4.2/finite-source-gap-decisions-34.jsonl.gz. Keep earlier scripts/receipts in their original directories. All source hashes checked. Rollback: use previous frozen SQLite, not deletion or mutation of old decisions.

Not a stage completion certificate: 850 protected groups (1,615 exact scopes) remain for independent assessment without use as development labels; the development archive queue retains four boundary holds and one composite partial replacement; remaining intake gates still require reading-level checks; finite-gap packet retains 28 insufficient records and three original donare slots without exact edition crosswalk. Full pinned raw dictionaries and carrier archives could not be materialized from the current Project. Existing sources and owner decisions retained. No production switch or independent evaluation claim.
