# Stage 6.4.3 conditional REGUL family scope review (EN)

Conditional continuation only. Main V181 is unchanged and remains unrecovered. Conditional queue: 221 → 210 exact English source readings.

The shared documented word-formation route is Latin `regula → regulō` and the established full target heads `regulate` or `regulatory`. Individual source heads, physical slots, and hashes are preserved. For regulatory, the pinned French dictionary entry explicitly derives it from English regulate + -ory and separately gives its functional and normative meanings. Exact English definitions and linked nouns were checked separately instead of granting all same-spelling senses.

Eleven exact entries resolved: six verb formations (autoregulate, crossregulate, downregulate, dysregulate, osmoregulate, upregulate) and five adjective formations (autoregulatory, crossregulatory, hemoregulatory, immunoregulatory, osmoregulatory). Their established first formative remains `-ō`. The unresolved nominal candidates are not granted the admissibility of the verb or adjective; the archived member regulation denotes instituting prescriptions. No comparison, frequency, confirmed membership, or leader changed.

Input exact conditional SHA-256 `1a8967b7a6a76ea389211d18f1b78a04fe27f0d975d66b6effb8f0cdc3104b80`; previous queue SHA-256 `6489d813011737376996ff49decf069cf1c724b34335c113d0ce022b59b5fdbd`; original V163 integration script SHA-256 `fb41b120afbbdb59329ea7ae6c98a6636704b91b1e969751e6d36ea462503e1f`.

```sh
python3 -m unittest -v test_scope
python3 reconcile.py --base base.sqlite --queue queue.gz --v163-script integrate163.py --output result.sqlite
python3 reconcile.py --base base.sqlite --queue queue.gz --v163-script integrate163.py --audit result.sqlite
```

With Python 3.13.5 / SQLite 3.46.1: two byte-identical builds, 259 original tables fully checked, no foreign-key or integrity failures. Exact page-delta replay reproduced SQLite `530eaa285dd43fec3102049ef001cf48b634ef8a55c7cf0c97f3f6e19290efa5`. Delta SHA-256 `1394f8ab5c95c0636c84b16c0bffbf86c5ba972a07f636e32fb57d589e3238c7`, queue decoded SHA-256 `2bbb0a4f0f4dc1a193d226f446b8ae80909e57f350c731d119685a641b590df7`.
