# D420 · Происхождение словообразовательных решений

[Скачать ZIP с одной базой SQLite](interal.zip). Для отката доступна [D419](../d419/interal.zip).

В formation_history собраны 5 831 словарная позиция. Ключ позиции состоит из census_id и slot. Поле sense_offset указывает позицию значения в исходной словарной статье. В 4 473 строках есть указание на модель. Это сведения о словообразовании. Они сами по себе не меняют статус членства.

| Таблица или представление | Что в нём хранится |
|---|---|
| formation_record | Исходный статус, модель всей позиции, условная гипотеза, указатели на варианты и словоформы |
| formation_proof | 4 068 обоснований для 4 053 позиций. У 2 297 координаты продублированы внутри доказательства. У остальных связь задана включением в исходную запись |
| anchor_path | 6 866 ссылок на 1 141 опорную запись. Уникальных пар «позиция и опорная запись» 4 707 |
| earlier_evidence | 4 128 ссылок на 3 963 хеша записей из 76 таблиц D414 |
| formation_route | 2 127 ссылок на конкретные версии разбора с идентификатором, таблицей и контрольной суммой |
| scope_overlay, overlay_reference | 456 последующих разборов и 468 ссылок из их списков sources. Повторные и зависимые источники могут совпадать |
| hold_path | 1 279 ссылок на основания для 1 278 отложенных значений. У absolute state два основания |

Изначальное написание uerax в условном разборе veraciously сохранено. При сверке опоры veracious использован прежний ключ соответствия из model_alias. Поля recorded_model, resolved_model и current_model позволяют проверить переход. Исходная условная гипотеза не становится действующей моделью автоматически.

В pointer указан путь JSON Pointer внутри original_slot из stage643_v406_reviewed_scope_formation в D414. Для поиска исходной строки используйте census_id и source_slot, равный slot. В proof_hash хранится SHA-256 упорядоченной компактной JSON-записи UTF-8. Остальные хеши отсылают к исходным строкам. Для двух русских отложенных значений проверка находится в stage643_v158_exact_ru_review. Включение сведений из старых таблиц не меняет прежние решения. Отдельная проверка внешних сайтов по каждой из 468 ссылок в эту сверку не входит.

```sql
SELECT * FROM formation_history WHERE word='veraciously';
SELECT * FROM anchor_path WHERE recorded_model<>current_model;
SELECT * FROM hold_path WHERE word IN ('absolute state','рояль','мебель');
SELECT n.word,n.glosses,r.url,r.locator
FROM national_dictionary n JOIN overlay_reference r USING(census_id,slot)
WHERE n.word='downmarket';
```

## Воспроизведение

Python 3.11+, запуск из каталога d420. Готовая выборка входит в репозиторий. Побайтовое сравнение рассчитано на версию SQLite в receipt.json.

```sh
python3 test_index.py
mkdir work
unzip -p ../d419/interal.zip interal.sqlite > work/parent.sqlite
python3 build.py --dry-run work/parent.sqlite work/interal.sqlite
python3 build.py work/parent.sqlite work/interal.sqlite > work/receipt.json
python3 ../d418/pack.py work
unzip -p interal.zip interal.sqlite | cmp - work/interal.sqlite
```

Для полной сверки с исходными таблицами запустите извлечение из 63 исходных частей. Контрольная сумма распакованного результата должна совпасть с input в receipt.json.

```sh
python3 ../d416/unpack.py work/source.sqlite
python3 trace.py work/source.sqlite work/parent.sqlite work/trace.json.gz
gzip -dc work/trace.json.gz | sha256sum
```
