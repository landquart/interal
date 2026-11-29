# Проверки и замеры этапа 2.1

База всех новых прогонов — `e924caed1e6944ef286ecb15d41b916214033267`. Среда — Linux, Node v24.22.3, Python 3.12.14. Cold в локальном runtime-прогоне означает новый объект загрузчика и пустой кеш приложения. Системный файловый кеш не сбрасывался. Warm — повтор точного запроса на том же объекте. Пиковый RSS — процесса или дочернего процесса, а не размер JS heap. Сеть и генерация ответов моделей не входят в эти замеры.

## Тесты

| Проверка | Итог |
|---|---|
| `npm ci` | Успешно, 11 пакетов, зависимости по lock |
| Полный `npm test` | 99 файлов из 99, 81,395 с. Первые неполные checkout-прогоны остановились на отсутствующих audit locks. Полный запуск после восстановления исходных файлов из того же SHA прошёл |
| `npm run test:associative-families` | 18 из 18. В том числе реальные опубликованные шарды для nitidus и коротких RU aliases |
| Две команды Vercel deployment gate | Статический v4 прошёл. Legacy gate штатно пропущен, поскольку обнаружен статический индекс |
| `npm run test:browser` | UI-регрессия прошла с headless Chromium из временного окружения. Штатный browser download не установился, версии среды приведены в протоколе |
| Production Playwright v5 | Desktop и mobile прошли. 4 проверки transport: offline, timeout, corrupt, not found. Запуск через прокси с исключением проверки сертификата только в процессе Chromium. Целостность опубликованных файлов независимо проверена через HTTP и SHA-256 |
| Новый census v5 | Все 2048 gzip прочитаны. Счётчики семей, алиасов и членств совпадают с независимой сертификацией предыдущего идентичного дерева |
| Эталон 1.2 | 43 из 43 заявленных файлов совпали по SHA-256. 2 независимо восстановленных членства, 13 238 записей без независимого решения |
| Новый повтор сборок | Импорт трёх выписок в двух каталогах и evidence graph в двух каталогах совпали побайтно. Две 10 000-строчные сборки candidate v1 совпали по всем файлам, кроме timestamp манифеста |

Технические тесты в `npm test` включают отдельные Python suites через Node-обёртки. `scripts/run-tests.mjs` останавливается при первом сбое и не включает browser-тесты из подкаталога `tests/browser`. Проверка GitHub workflow runs для base SHA через интерфейс, фильтрующий pull-request runs, вернула пустой список. Конфигурация `.github/workflows/tests.yml` запускает push только по main и pull_request. Ветка аудита не запускает этот workflow отдельным push.

| Класс ошибок | Что действительно проверяется | Остающийся пробел |
|---|---|---|
| Омонимия и полисемия | Offline importer/graph проверяют namespace/source identity, scoped evidence. Нормативные тесты проверяют обязательные sense scopes и конфликтующие решения | Нет независимой матрицы омонимов и полисемии v5. Тест stable ID подтверждает графический ключ, не различение значений |
| Ложные этимологические объединения | `associative-family-production`, corrective v5, normative, evidence graph. Контроли proto, compound containment, wide etymon и review gates | Прохождение контролей не удостоверяет все реальные auto-assignments. Тест union-find не эквивалентен исполнению `buildFamilies` |
| Неверное членение и модель | Morpheme parser, Russian model, strict frequency representative и model selection. Известные деривационные цепочки, аффиксные границы и fallback | Нет измерения Precision/Recall по документированным цепочкам всех языков. Согласованность с текущим parser по ключам не доказывает корректное членение |
| Случайное формальное совпадение | Root matcher, candidate finder, affix boundary и static index. Контроли NFC, транслитерации, границ и выдачи при коллизиях | Точность границ отделена от лингвистической связи. Полнота приблизительного поиска не покрыта, канал выключен |
| Дубликаты и сохранность ID | Index builder/validator, materialization, v5 baseline, quota/routing. Согласованность shards, языка, aliases и raw IDs | Нет переносимой проверки сохранности sense ID между legacy и новым каталогом. Runtime сознательно схлопывает пути для одной графической леммы |
| Частоты и вычисления | Source descriptors, streaming parser, frequency-only top-five, numeric, thresholds, demographic weighting | Контракты текущих формул проходят. Новое A=Di и произведение P не приёмочные проверки production suite. Нет доказанного sense-specific IPM |
| Потеря членств | Corrective, repository materialization, v5 baseline/restore, finite release atomicity, real routing repairs | Полная лингвистическая ревизия отсутствует. Два независимых положительных примера fac не возвращаются текущим маршрутом кандидатов |

## Новые замеры

| Операция | Реальный вход и работа | Wall time | Пиковый RSS / данные |
|---|---|---:|---:|
| Импорт и нормализация, A/B | 35 закреплённых выписок UDer, GLeMM и MorphyNet, 257 строк, 151 нормализованное представление отношений | 0,0716 / 0,0662 с | 15 360 KiB; 179 556 байт результатов на прогон |
| Evidence graph, A/B | Существующая закреплённая пилотная проекция v6 и записи источников в `evidence_graph/fixtures` | 0,4802 / 0,4431 с | 23 836 KiB; совпадение дерева вывода |
| Candidate legacy build, A/B | Реальный dlexDB, 10 000 строк на прогон | 1,5633 / 1,4578 с | 408 960 / 405 400 KiB; 5 569 522 байта на прогон |
| Candidate legacy build, scale | Тот же dlexDB, 40 000 строк | 1,9231 с | 455 748 KiB; 22 467 346 байт |
| Полный обход v5 | 2048 сжатых shards, 720 542 711 байт. 2 456 543 семьи, 1 934 050 aliases, 10 078 319 membership rows | 156,530 с | 190 860 KiB |
| Корневой поиск, 13 пар | Реальные v5 gzip, 2–1126 возвращённых кандидатов на запрос | 61,518–1336,339 мс cold; 0,090–5,454 мс warm | 4–32 cold reads; 0 warm; до 7 325 647 байт gzip на запрос |
| Поиск предлога, 2 пары | Реальный v4; `inter/es` 2077 кандидатов, `ocul/fr` 31 | 17,724–153,923 мс cold; 0,825–43,179 мс warm | 10–25 cold reads; 0 warm; до 4 132 798 байт JSON |
| Процесс runtime, все 15 пар | Общий peak включает распаковку и дополнительные чтения для проверки повторных маршрутов, свежий loader для каждой пары | Индивидуальные задержки выше | 607 148 KiB |

Формат 10 тыс. → 40 тыс. увеличил размер вывода в 4,03 раза, RSS в 1,11–1,12 раза. Фиксированные расходы и чтение одного исходника делают эти две точки недостаточными для прогноза полной сборки. В сценариях v5 доминирует чтение, распаковка и JSON parse целых shard buckets. У `val/fr` найдено 15 alias targets, 1126 лемм размечены в нескольких исходных семьях, но у каждой выдана одна семья. Точные числа для всех сценариев, таблица путей и RSS приведены в [runtime.json](runtime.json). Побайтовые повторные сборки, браузерный протокол, SHA и список npm-тестов собраны в [checks.json](checks.json).

Из 2 456 543 family records 2 435 769, или **99,15%**, имеют источник `surface_singleton`; 20 767 — `wiktionary_non_proto_etymology`, 7 — seed/manual override. Это распределение механизма генерации, не измерение качества. На проверенном наборе максимум 23 family IDs на alias; ни один имеющийся alias не превышает лимит 25. Риск относится к росту данных. Отдельно 699 исторических lemma IDs без текущих членств и 3 332 240 материализованных лемм с несколькими семьями установлены предыдущим независимым SQLite аудитом идентичного дерева. Новый streaming census не пересчитывает уникальные lemma IDs.

На 15 runtime-запросах проверялось обнаружение. Качество подтверждения по значениям не измерялось. `fac/de` дал 23 записи и пропустил два независимо подтверждённых в архиве checkpoint.1 слова. Эта проверка измеряет конкретное отсутствие в исходной выдаче loader. Дополнительный пользовательский ввод и Qwen-путь на этих двух словах не запускались. Общая полнота или точность из двух случаев не выводится.

Независимая численная контрольная точка из методологии: Di 75, Pr 100, Sh 25, F 60. Production A 75, P 69,365 вместо P 45. Разницу по A видно в другой комбинации при том же Di: Pr 0, Sh 100 дают A 33,75 вместо 75. Эти проверки не меняют формулы. Статическая конфигурация vs direct frequency сравнивалась для всех шести языков. Отклонения только de, es, fr, по списку в `runtime.json`.

Исторические данные с другим охватом: в октябре полный SQLite census занимал 1089,276 с при пике 255 552 KiB и базе 972 914 688 байт. Октябрьская сертификация импорта независимо прогнала 9 404 068 записей и 13 partitions. Архивные замеры описывают соответствующие снимки, не экстраполируются на текущую среду. [V5 baseline](../associative-family-v5-baseline/V5-BASELINE-CERTIFICATION.md) · [Морфологический корпус](../associative-external-preparation/FULL-SOURCE-CERTIFICATION.md)

## Повтор запуска

Из корня рабочего дерева с данными production:

```sh
npm ci
npm test
npm run check:associative-index-deployment
npm run check:associative-search-index-deployment
npm run test:associative-families
python3 audit/associative-index-stage-2.1/replay.py --etalon /path/to/checkpoint.zip
python3 audit/associative-index-stage-2.1/census.py
node audit/associative-index-stage-2.1/runtime-probe.mjs
```

Импорт и граф запускались дважды с отдельными временными output roots. Пример одного из запусков:

```sh
python3 associativvordes/importers/morphology_import.py \
  --lock associativvordes/importers/fixtures/source-lock.json \
  --raw-root associativvordes/importers/fixtures --output-root /tmp/interal-import
python3 associativvordes/evidence_graph/build_graph.py \
  --records associativvordes/evidence_graph/fixtures/records.ndjson \
  --registry data/morphology-evidence/sources/source-lock.json \
  --v6 associativvordes/evidence_graph/fixtures/v6.json.gz \
  --v6-lock associativvordes/evidence_graph/fixtures/v6-lock.json \
  --output /tmp/interal-graph
```

Статус полного воспроизведения v5 и полностью независимой оценки семей остаётся ограничен отсутствующими историческими исходниками и состоянием эталона. Порядок следующей проверки: независимое сопоставление известных положительных и отрицательных случаев на уровне значений, раздельные метрики обнаружения и подтверждения, сопоставление F/A/P с независимым расчётом, сравнение полноты отдельных каналов и исследование потерь при миграции IDs.
