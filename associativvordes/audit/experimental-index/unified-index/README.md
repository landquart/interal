# D422 · Структурный индекс Интераля

[Скачать базу SQLite в ZIP](d422/interal.zip) · [Состав, запросы и проверка](d422/README.md)

Для распаковки ZIP с LZMA подойдут 7-Zip или Python. В catalogue доступны 8 584 записи по 115 рабочим семьям. В record_path можно проследить происхождение записей и отделить действующие от 64 записей вне каталога. Словарные ссылки и архивные цепочки включены в базу. Для проверки всей последовательности сборок используйте d422/verify.py.

## D421 · Индекс и проверка спорных значений

[Скачать SQLite в ZIP](d421/interal.zip) · [Выводы по 21 значению](d421/README.md)

Для четырёх значений подтверждается связь с семьёй при нескольких возможных словообразовательных путях. Исследовательские выводы доступны в scope_review. Каталог сохранён без новых допусков.

## D420 · Индекс с историей словообразовательных решений

[Скачать SQLite в ZIP](d420/interal.zip) · [Проверить происхождение решений](d420/README.md)

В formation_history собраны 5 831 позиция словарей. Проверить опорные слова можно через anchor_path, причины отложения через hold_path, состав каталога через membership_register.

## D419 · Единый реестр Интераля

[Скачать SQLite в ZIP](d419/interal.zip) · [Реестр и история приёма](d419/README.md)

Для 8 584 записей каталога и 64 отдельных записей приёма теперь можно проверить статус и происхождение в одном представлении membership_register. Число активных записей не изменилось.

## D418 · Структурный индекс Интераля

[Скачать SQLite в ZIP](d418/interal.zip) · [Как проверить решения и словарные значения](d418/README.md)

В этой версии можно проследить решения о включении и исключении по отдельным значениям. Состав каталога D417 сохранён.

## D417 · Структурный индекс Интераля

[Скачать SQLite в ZIP](d417/interal.zip) · [Состав и воспроизведение](d417/README.md)

Основная рабочая версия включает подтверждённые членства без однозначной модели. Предыдущие версии сохранены для проверки и отката.

## D416 · Структурный индекс

[Открыть описание и файлы D416](d416/README.md) · [Скачать SQLite](d416/interal.sqlite)

Рабочая сборка содержит семьи, модели, лексемы, значения и ссылки на исходные данные. Частотный расчёт и оценка ассоциативности вынесены за пределы сборки. D415 и более ранние этапы сохранены для истории и воспроизведения.

## Historical D414 development index

The previous baseline was [D414](https://github.com/landquart/interal/actions/runs/49084389416). D411 and D413 are superseded. Their auxiliary archive views included internal validation data and a review proposal for a validation-only family. Do not use those views to train, tune, evaluate or select candidates. No change was made to production or to previously confirmed decisions. Prior inspection of the validation example means it cannot be claimed as unseen.

The immutable D407 substrate retains historical data from multiple partitions. Only the d414_* projection and its exports are intended for development. split_lock.py reconstructs split.b64 from the original v25 SQLite. It checks disjoint family and lexical IDs. The 7,651 development rows include 545 records removed from the old working register. Later decisions stay separate. There are 112 original development families and 28 internal validation families. Within D414, scopes.jsonl covers the 8,188 current bindings including owner decisions. family-coverage.jsonl covers the original 112 × 6 development cells. The primary rank projection contains 4,007 nonempty models. The working projection includes an extra counterfactual. Never add these projections together.

To reproduce the artifact use [the workflow](../../../../.github/workflows/interal-d414.yml) or supply the uncompressed D407 SQLite and the pinned ET1.1 database directory. Use an unused output path.

```sh
python d414.py source.db database output --dry-run
python d414.py source.db database output
python lineage.py v25/intake-v25.sqlite output/interal-d414.sqlite > fresh.jsonl
base64 -d lineage.b64 | gzip -dc | cmp - fresh.jsonl
```

The lineage ledger records 395 bases, 84 unresolved roles, 44 owner dispositions and 45 historical derivative records. For the last 45, 13 have historical alternatives, two have protected holds, one needs membership review, six more have frozen unbound status, two more have v25 queue dispositions and 21 lack these links. These categories describe the audit and cannot authorize new membership. The 33 successor links use an explicit owner reference and equal lexeme and sense IDs.

Source details

- pack_v26.py reconstructs the compressed gloss projection from the v26 handoff with the original identity table. Every row is bound to an ordered eight-field identity digest. The owner meaning hints come from v25 owner_family and are unapproved.
- Kaikki.org / Wiktextract (Tatu Ylonen, LREC 2022), English Wiktionary contributors, [CC BY-SA](https://creativecommons.org/licenses/by-sa/4.0/). Per-article URLs and hashes are in readings.json. The 66 supplementary articles differ from frozen rows. They provide no automatic substitution. Source histories remain with the corresponding Wiktionary entries.
- Historical intervals are preserved only in the archived source. No score, model service, frequency assignment or representative selection is required to build D416.
- D414 retains 116 unknown upper limits. It never writes to the original IPM tables. To roll back, select the unmodified D407 source.

## Historical D403 build

The [unified index workflow](../../../../.github/workflows/interal-unified-index.yml)
produces **one standalone file**: `interal-associative-index.sqlite`. Download the
`interal-associative-index` artifact from a successful run. GitHub Actions wraps
it in a ZIP for transport; the ZIP contains only that SQLite file. The SQLite
file exceeds GitHub's normal Git blob limit, so the repository tracks the build
and its pinned inputs, and GitHub Actions hosts the generated file as an
artifact for the successful run. GitHub Actions retention applies.

* The experimental IPM checkpoint at
  `f355ca45665d5e42a1acb830c052c2be3fe7b2b8` provides the verified source observations,
  bounds, current rankings and their history.
* The national checkpoint at `9e0e5c8cde379d98938f00222ff68ad0eff2936b`
  provides the development formation evidence. Its latest scope view is
  `stage643_v403_effective_scope_formation`. It doesn't admit new canonical
  memberships and doesn't override the IPM profile's ranks.
* `interal_unified_index_provenance` records both immutable inputs.
  `ipm_lexeme_source` retains all 56,650 pairs, including 116 without upper
  bounds and five open ruWaC pairs. Unavailable frequencies are not zero.

The build validates the immutable SQLite hashes, checks that shared structural
identities agree, verifies the copied national rows and effective view, and
opens the combined database independently. CI builds twice and compares the
SQLite files byte for byte. The public calculator, production data and raw
source files are unchanged.
