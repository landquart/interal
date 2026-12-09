# Stage 6.4.3 / V181 D110: recover German subtitle form unions

The complete DE 2018 FrequencyWords normalization was replayed from the
exact original raw file and supplied lookup version. Its unfiltered
historical JSON hash reproduces the pinned prior full artifact. The four
targeted spelling rows agree in the historical and approved cleaned
versions. German spelling is lowercased before lookup, so the two inflected
forms remain in different buckets. Taking only the singular row would give
an invalid upper bound.

* Datei / Dateien: 1,971 original tokens in the disjoint spelling-bucket
  union, subtitle upper 12.687548 IPM (outward rounded).
* Präposition / Präpositionen: 25 in the disjoint union, upper 0.160928 IPM,
  shared across both exact unresolved readings and not duplicated.

All values are upper bounds for the relevant source, not direct semantic
frequencies. Combining them with the already verified DLEX caps gives
conditional F intervals [0,81.94869436569996] for Datei and
[0,67.53820923004604] for each alternative reading of Präposition.
Leipzig/web capitalization and source transfer still lack closure and are
kept unbounded; neither dominance nor a representative is inferred.

Two complete runs matched. No canonical admission, F write, ranking
transition or counted closure. The exact Datei documentary reference
D107 remains separate. All source/lookup and receipts are pinned by the
replay script; run against the DE source-lock and D94 DLEX / D106 handoff.

* Corpus denominator: 155,349,177 normalized tokens.
* Verified historical JSON SHA-256:
  `55abda4905e1f1de43ca5e7abf02265684044c0a4e6045c0adc14f90a22bd6d2`
* Receipt SHA-256:
  `3de51cd72a56a9d7b048b87d12759d46a00b42e03f962cacce3adc911f2888cf`
