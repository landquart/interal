# Восстановление словарной очереди 6.4.3

Из приложенных архивов восстановлены закреплённая исходная база и SQLite каталога. SHA-256 исходной базы `dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1`.
SHA-256 каталога `328e40fe01297e9b4341af3edf465f5848352aea990884edd384b6dfbee6ccef`.
Из базы и двух журналов 6.4.1 восстановлен точный реестр из 114 решений. Его SHA-256 без сжатия `d9b0e858eed61a6776035fa2db807dd8d01c366abfdf9b05d1070e8b06beaee2`.

## Воспроизведение

1. Соединить маршруты `diagnostic-6.4.1/romance-native-results` и `diagnostic-6.4.1/explicit-prose-results` из предыдущего каталога исходных результатов с журналом `first-batch-evidence-45.jsonl.gz`. Для признака новой пары использовать списки `added-pair-scope-{de,es,ru}.jsonl.gz`. В пересечении с поисковыми маршрутами 233 пары.
2. Применить расчёт `merge_scoped_candidates.py`. Контрольная сумма 1322 кандидатов совпала с `productive-native-proposals-receipt.json`.
3. Выбрать 220 дополнительных пар без ранее привязанного значения по условию из `extract_native_readings.py`. К их маршрутам привязать записи `remaining-native-batch-decisions-240.jsonl.gz`, `native-confirmed-branch-readings.jsonl.gz`, `native-extra-es-readings.jsonl.gz` и `exact-methodology-exclusion-controls.jsonl.gz`. Ключ привязки включает запрос семьи, язык, лемму, SHA-256 издания, строку и SHA-256 статьи. Слот значения берётся из привязанного журнала. Найдены все 303 локатора значений. У двух уже исключённых значений есть локаторы, а полный исходный текст отсутствует. Оригинальный файл чтений целиком не восстановлен.
4. Выполнить `screen_new_membership_packet.py` с каталогом из архива и восстановленным реестром решений. В исходной сверке 149 пар удержаны, 71 пара прошла предварительный фильтр. Затем проверить 107 словарных значений этих 71 пары. Решения по точным значениям внесены в `membership-documentary-links-20261203.json`. Причины и источники сохранены в каждой добавленной записи, итоги в `native-membership-recovery-receipt.json`.

## Открытые вопросы

- 3 декабря владелец исключил четыре немецких образования с `Tempo-` в значениях, связанных со скоростью, из семьи `tempor`. Решение закреплено за четырьмя точными слотами и внесено в журнал исключений.
- Владелец также исключил испанское `tejerse` в значении «перекрещиваться в танце» из `tex` и `hacible` «то, что можно сделать» из `fac`. Связь со словарными статьями сохранена без переноса решения на другие значения.
- Два значения `escriturario`, обозначающие человека, требуют привязки к существительному. В исходной статье их часть речи помечена как прилагательное.
- Для значения `reglaje` о наблюдении перед нападением требуется подтверждение происхождения точной коста-риканской лексемы.
- В `native-membership-unresolved-scopes.json` для каждого оставшегося значения указаны локатор и ссылка на исходную строку с причиной открытого статуса. В том числе сохранены открытые значения лексем, для которых есть решение по другому значению.

Обработка ограничена восстановленной словарной очередью. Рабочие документальные решения имеют область отдельного значения. Production, нормативные записи и независимая тестовая выборка не менялись.


## Additional pass, 2026-12-03

All 17 open slots from the recovery receipt were rechecked against their pinned journal lines and grouped supplementary sources. See `stage643-native-membership-final-pass-20261203.json` and `native-membership-final-pass-receipt-20261203.json`. Eight documentary outcomes added; three further membership findings supported but pending correct lexical IDs/POS; six evidence gaps retained. No previous exact decision modified. This is documentary resolution of the recovered queue, not proof of complete stage acceptance. Full catalog replay and CI validation remain required.
