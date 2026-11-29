# Проверки и машинные результаты

База данных и движка — `e924caed1e6944ef286ecb15d41b916214033267`. База публикации — `23287009bb2f51a0e0fd16b47f7bcc9adbf47bfb`. Среда — Linux, Node v24.22.3 и Python 3.12. Скрипты предназначены для запуска из корня репозитория. Артефакты хранят только результаты диагностики, исходные архивы должны быть доступны по исходным ссылкам или как предоставленные файлы.

| Результат | Контракт |
|---|---|
| `census.json` | Счётчики всего v5, метки разных уровней, family-size/language bins, технические аномалии и знаменатели 205 страт |
| `samples.jsonl` | По одной строке из каждой страты. Зафиксированы словоформа, lemma ID, family ID, размер и качество. Само включение в файл не является вердиктом |
| `controls.json` | Перечень точных совпадений для исходно заданных слов из сканирования v5 |
| `family-locators.json` | Выбранные из v5 структурированные ссылки на семьи и леммы, включая поля этимонного ключа и несколько строк его bundle. Это provenance проверяемой гипотезы |
| `source-census.json` | SHA-256 и счётчики EtymDB, архива Фасмера, структуры эталона, семейных bundle |
| `wiktextract.json` | Полный проход по отдельному предоставленному gzip, покрытие полей, форм и overlaps со старым v5 |
| `import-inventory.json` | 35 pin descriptors и физический счёт исходников, исторические и текущие квитанции, число строк SWOW и input lock v5 |
| `frequency-*.json` | 23 корпуса, исходные идентификаторы, покрытие, IPM и полный join сохранённых наблюдений |
| `reviewed-cases.jsonl` | 26 утверждений о конкретных чтениях и маршрутах с независимыми источниками, только для разработки |
| `raw-frequencies.json` | Проверка трёх исходных файлов и 483 643 выходных строк по прежним журналам |
| `models-*.json` | Локальные вызовы морфологии и калькулятора, current vs исторический список файлов на одинаковых текущих байтах |

## Запуск

```sh
audit_dir=audit/associative-index-stage-2.2
out=/tmp/interal-stage-2-2
mkdir -p "$out"
python3 "$audit_dir/census.py" --output "$out"
for lang in en de fr es it ru; do
  python3 "$audit_dir/frequencies.py" --language "$lang" > "$out/frequency-$lang.json"
  node "$audit_dir/models.mjs" "$lang" > "$out/models-$lang.json"
done
python3 "$audit_dir/source_census.py" \
  --etymdb /path/to/pinned-EtymDB \
  --vasmer '/path/to/vasmer-master(1).zip' \
  --etalon /path/to/Interal_etalon_stage_1_2_checkpoint_1.zip > "$out/source-census.json"
python3 "$audit_dir/wiktextract_census.py" \
  '/path/to/raw-wiktextract-data.jsonl(1).gz' > "$out/wiktextract.json"
```

Для аудита офлайн-импорта использовались оригинальные дескрипторы из `data/morphology-evidence/sources/source-lock.json`. Реплеи выбирают полные входы, по одному на производный французский, немецкий, английский, испанский, итальянский и русский MorphyNet. Ещё два запуска используют вложенные UDer en-WordNet и ru-EtymWordNetRU. Реплей GLeMM содержит пару итальянских defs/pairs с одной ревизии. Дескрипторы выбранных файлов сохраняются буквально, код строит вывод только в отдельном каталоге. Команды:

```sh
python3 associativvordes/importers/fetch_sources.py \
  --lock data/morphology-evidence/sources/source-lock.json --raw-root /tmp/interal-raw
python3 associativvordes/importers/morphology_import.py \
  --lock /tmp/subset-lock.json --raw-root /tmp/interal-raw --output-root /tmp/interal-replay
python3 associativvordes/importers/audit_import.py \
  --lock /tmp/subset-lock.json --raw-root /tmp/interal-raw --snapshot /tmp/interal-replay/BUILD_ID
python3 "$audit_dir/import_inventory.py" --raw-root /tmp/interal-raw \
  --new-audit-results "$out" > /tmp/interal-import-inventory.json
```

## Выполненные тесты

Новый набор специализированных тестов на том же коде — 113/113. Проверены v5 production, нормативный контракт, source/evidence graph, внешние импортёры, морфологический parser v2, границы аффиксов, дескрипторы частот и политика выбора моделей. Полный npm test на той же версии движка прошёл в 2.1, 99 файлов. Данные и скрипты аудита в production не загружаются.

```sh
node --test tests/associative-family-production.test.mjs \
  tests/associative-normative.test.mjs tests/associative-evidence-graph.test.mjs \
  tests/associative-external-import.test.mjs tests/associative-morpheme-model-parser-v2.test.mjs \
  tests/associative-affix-boundary.test.mjs tests/frequency-loader-source-descriptors.test.mjs \
  tests/associative-model-selection-policy.test.mjs
```

Для пересчёта трёх частотных адаптаций из исходников:

```sh
python3 "$audit_dir/raw_frequencies.py" --lexik /path/to/lexik.gz \
  --lifcach /path/to/lifcach.zip --dlexdb /path/to/lem.tsv \
  --frequency-audit /path/to/Interal_frequency_audit.zip \
  --dlexdb-audit /path/to/dlexdb_audit.zip
```
