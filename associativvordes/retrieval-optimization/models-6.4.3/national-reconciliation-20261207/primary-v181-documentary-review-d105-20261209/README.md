# Stage 6.4.3 / V181 D105: exact fine and extraordinär, joined frontier

The newest overlay registers **9 provisional formations for 18 exact scopes**
in a separate evidence sidecar, not the experimental or production index.
The prior sixteen exact D104 payloads are byte-equivalent.

* **English fine, impose a penalty:** the original NED v. IV pp. 226–229
  identifies the exact v.2 §8 under the noun-derived verb; the noun has the
  Old French *fin* and Latin *finis/finem* route. The separate ending verb goes
  through French *finer*. The payer-side derivative and other homographic
  senses do not certify the imposed-side sense or its frequency.
* **German extraordinär:** Pfeifer documents the phrasal Latin history
  *extra ordinem*, an early German Latin-based layer, and later French
  influence. The 1570 DRW witness independently attests the early adjective
  in an administrative meaning. Neither proves an exclusive immediate
  modern donor or eliminates Duden's competing Latin segmentation. The
  draft does not merge it into the ordinary adjective model.

The attached `triage.py` reconstructs and actually applies the evidence join
using the full family+census+source tuple, not the spelling. It verifies
that all 18 drafts are from formerly unbound registry cases, puts the two
typed `precognition` bounds in that lane, and scopes the single earlier
frequency exclusion to the `status` hypothesis only. Of the 52 V181 records
remaining, 5 still have the registry-evidence blocker without a draft;
the other 29 have different first blockers. None of the 52 are counted
closed here. The 499/551 V181 result remains separate from the V182 audit.

Two fresh JSON/SQLite overlay runs and two routing runs reproduced
identically. The same read-only replay instructions as D101 apply; the
triage adds the frozen D86 JSON gzip, D97 proof, and D102 sense-bounds
receipt. The protected decisions, normative data and frequency observations
were not changed. The 270 targeted engine tests passed.

* Supplement SHA-256: `ea76c2a46e659b4e81549d577a19a31ea3bdb7492773f933443abc861046c6b6`
* JSON SHA-256: `0f57b6ac2c6e2cb8d6c0005411c6df3440bde247b997ce151e3110c716f0aa70`
* Rebuilt SQLite SHA-256: `0a20f46cc718786ee077eb6a5f31ec7bf4e9d60c669998c1f2bcc301f74edfd9`
* Applied routing SHA-256: `98ddad41247c2c11406c62693cc92138b109d3d4e0ee5a71e0feb2f2598712c1`
