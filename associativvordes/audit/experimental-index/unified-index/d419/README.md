# D419 · Единый реестр и история приёма

[Скачать ZIP с одной базой SQLite](interal.zip). Для отката доступна [D418](../d418/interal.zip).

В membership_register можно найти 8 648 записей по уникальному сочетанию семьи, языка, лексемы и значения. Для работы с действующим каталогом используйте catalogue либо условие active=1. В нём по-прежнему 8 584 записи. Все 64 дополнительные строки относятся к экспериментальному приёму 6.4.2. У них нет назначенной модели. Пять из этих строк содержат координаты без текста.

| Состояние | Число | Значение |
|---|---:|---|
| catalogue | 8 584 | Точная запись в каталоге D418 |
| reviewed_outside | 18 | Есть последующая проверка, запись остаётся вне каталога |
| split_reading | 1 | Для panificador раздельно записаны пекарь и устройство |
| separate_family_scope | 2 | Для donar и donare явно запрещён автоматический перенос da → don |
| intake_only | 43 | Есть исходное решение, прямой записи о последующей проверке в direct_model_review нет |

Для panificador в приёме указан пекарь. Предшествующее обоснование проверки обсуждало устройство под тем же ключом. В reading_boundary сохранены оба значения, условие владельца и ссылка на исходную составную запись. Условие для устройства нельзя переносить на пекаря. Публикация новых членств по этому расхождению не выполнялась.

## Проверка

В intake_path сохранены все 2 133 основания приёма, 388 ссылок на архив и 39 последующих проверок. Из этих проверок 20 относятся к действующим привязкам. В prior_hold доступны 26 прежних решений по 24 записям. Сведения о 25 связях с уже документированной лексемой проверены по семье, языку, лексеме и её заголовку.

В evidence_path поле source_word показывает слово из свидетельства. Для семи из 2 257 связей заголовки различаются. Это дополнительные свидетельства для четырёх слов. У каждого есть собственная запись с совпадающим заголовком. Само совпадение написания не доказывает тождество значений. Порядок проверки идёт от идентификаторов к координатам и хешам.

```sql
SELECT * FROM membership_register WHERE word='panificador';
SELECT * FROM reading_boundary;
SELECT * FROM intake_path WHERE active=0 ORDER BY disposition,language,word;
SELECT * FROM evidence_path WHERE word='эквивалентность';
SELECT * FROM membership_coverage WHERE outside_catalogue>0;
```

## Воспроизведение

Python 3.11+, запуск из каталога d419. Сборка использует готовую выборку intake.json.gz. Тесты сверяют все таблицы предыдущей версии в обоих направлениях и проверяют отсутствие повторов.

```sh
python3 test_index.py
mkdir work
unzip -p ../d418/interal.zip interal.sqlite > work/parent.sqlite
python3 build.py --dry-run work/parent.sqlite work/interal.sqlite
python3 build.py work/parent.sqlite work/interal.sqlite > work/receipt.json
python3 ../d418/pack.py work
unzip -p interal.zip interal.sqlite | cmp - work/interal.sqlite
```

Для независимого извлечения при наличии исходной базы приёма выполните следующие команды. В сборку входит только выборка разработки. Внутреннюю валидацию и исходные частотные таблицы процедура не изменяет.

```sh
python3 ../d416/unpack.py work/source.sqlite
python3 extract_intake.py intake-v25.sqlite work/source.sqlite work/parent.sqlite work/intake.json.gz
gzip -dc work/intake.json.gz | sha256sum
```

Хеш распакованной выборки должен совпасть с input из receipt.json. Побайтовое сравнение SQLite рассчитано на версию из того же файла.
