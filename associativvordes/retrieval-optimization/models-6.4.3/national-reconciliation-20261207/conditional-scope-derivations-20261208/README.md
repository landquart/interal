# Stage 6.4.3 conditional scoped derivations (EN)

Experimental conditional continuation only, not a reconstruction of the independent V181 national bundle. Main V181 (551 open) is unchanged. Conditional queue: 239 → 228 exact English source readings, no changes to confirmed memberships or source frequencies. No strict recorded-pool representative changed, and no global certification was added.

## Evidence and comparisons

Eleven readings are resolved with original article, language, physical slot and existing parent scope. The 2026-11-29 methodology is pinned by SHA-256 `2870f54af9ace3200707fa967fe99b040da825e9eb5dbbeeb6db15b5022a3d4c`.

- `tricomponent` adjective belongs to the component model, not composition; the graph-theoretic noun is not included.
- `prerevolutionary` and `postrevolutionary` retain the political reading (quoted usage locators); neither extends to physical rotation.
- `alternatingly` preserves the previously established `-n(us)` in the by-turns reading through the attested participle and adverbial suffix. The distinct knot sense is not used as the semantic anchor.
- `regioregularity` uses the documented `regio- + regularity` equation and the exact polymer sense. `thermosensitivity` has two independently verified readings; `radiosensitivity` narrows the named stimulus to radiation.
- The other exact readings are ordinary theatrical `nonactor`, societal `anticorruption`, and the research support reading of `cyberinfrastructure`.
- Four live comparisons moved and one retired comparison was restored, with the original numeric bounds in both mirrors. The two references `superextensive` and `superinjection` stay open: their technical readings have not been adjudicated, so their word-level comparison is not moved. No propagation across nav/navig.

## Reproduction

Use Python 3.13.5 / SQLite 3.46.1. Input database is the exact conditional build `bfc09e179bc62e5a6aecfae8e4a6684834f5a05da3a4517ae2eb83422aee73dd`, with previous queue `d0b032e7ae4fdd7666af42c494fee6025fa7a45379125934e4d4bb6a67f4f0f2`. Supply the original V163 integrate163.py, SHA-256 `fb41b120afbbdb59329ea7ae6c98a6636704b91b1e969751e6d36ea462503e1f`.

```sh
python3 -m unittest -v test_scope
python3 reconcile.py --base base.sqlite --queue queue.gz --v163-script integrate163.py --output result.sqlite
python3 reconcile.py --base base.sqlite --queue queue.gz --v163-script integrate163.py --audit result.sqlite
```

Two independently run deterministic copies were byte-identical; 257 original tables, foreign keys, integrity, exact held-slot exclusion and numeric observations passed audit. Replay with the existing `replay_national_sqlite_page_delta.py` exactly reproduced SQLite `8c68876546468ad95c4b25fd7e2cc6a053f1936daa311adce106699f78f578d3`. Scope delta SHA-256 `59b0dec3239d692b63133f84da77fb8d527655f6a3280ec7f5d4c8d78a6abe17`. Try no fallback that replaces main V181 with this conditional state.
