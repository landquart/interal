# Происхождение данных и условия использования

Это исследовательская выгрузка агрегированных частот: леммы, части речи, счётчики и IPM. В ней нет текстов новостей, выдержек из исходных статей, весов моделей или копий словарей. Журналы отделены от JSON загрузчика. Перед перепубликацией материалов проверяйте права источников и сохраняйте атрибуцию и описание преобразований.

## Корпуса

- **Leipzig Corpora Collection / Deutscher Wortschatz**, Universität Leipzig, итальянская пресса `ita_news_2012_1M`: [карточка и исходный корпус](https://repo.data.saw-leipzig.de/resources/de?identifier=lcc/corpora/11022000000002429A), [CC BY‑NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Для объединённого набора сохранено некоммерческое ограничение, связанное с этим источником. Коммерческие права на производные материалы не предоставляются этой выгрузкой.
- **Il Post**, ARTeLab, Nicola Landro, Ignazio Gallo, Riccardo La Grassa и Edoardo Federici, исходные тексты *Il Post*: [карточка](https://huggingface.co/datasets/ARTeLab/ilpost), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- **Fanpage**, те же авторы ARTeLab, исходные тексты *Fanpage*: [карточка](https://huggingface.co/datasets/ARTeLab/fanpage), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

В исходных наборах менялись нормализация, отсечение технических фрагментов, отбор языка, дедупликация, токенизация, проверка и лемматизация. Готовый JSON также не содержит резюме ARTeLab: исходная сборка использовала только поле `source`. Сведения лицензий на наборы не означают, что отдельно проверены права на распространение оригинальных статей. Никаких изменений лицензий ARTeLab не вносилось.

## Вспомогательные словари и модели

- [Stanford Stanza](https://stanfordnlp.github.io/stanza/#license) и [карточка итальянских весов](https://huggingface.co/stanfordnlp/stanza-it): Apache 2.0; исходные обучающие деревья имеют отдельные лицензии. Для Stanza проверяйте версии и SHA-256 в метаданных.
- [UDPipe 1 (ÚFAL)](https://ufal.mff.cuni.cz/udpipe/1): программный компонент MPL 2.0; [веса пакета UD 2.5/191206](https://ufal.mff.cuni.cz/udpipe/1/models) имеют отдельные условия CC BY‑NC‑SA. [ISDT](https://universaldependencies.org/treebanks/it_isdt/index.html) и [VIT](https://universaldependencies.org/treebanks/it_vit/index.html) r2.15 атрибутируются отдельно по их карточкам.
- [fastText lid.176.bin](https://fasttext.cc/docs/en/language-identification.html) применялся при очистке; опубликованные веса предоставляются по CC BY‑SA 3.0. [pycld2](https://github.com/aboSamoor/pycld2) использовался как независимая языковая проверка.
- [Morph‑it!](https://docs.sslmit.unibo.it/doku.php?id=resources:morph-it) 0.48, Eros Zanchetta и Marco Baroni: проект указывает CC BY‑SA 2.0 / LGPL. [Kaikki/Wiktextract](https://kaikki.org/dictionary/Italian/) и [выгрузка Wikizionario](https://kaikki.org/itwiktionary/Italiano/): атрибуция участникам соответственно English Wiktionary и Wikizionario, условия CC BY‑SA 4.0 для использованных материалов.
- [dbmdz Italian Electra base](https://huggingface.co/dbmdz/electra-base-italian-xxl-cased-discriminator): MIT по карточке весов; эта модель применялась только в проверках и адресно ограниченных предыдущих рабочих пакетах, не в экспорте Stage 8.

Лицензии программ, весов, словарей и исходных текстов приведены отдельно; нельзя считать весь проект или итоговые частоты автоматически выпущенными по лицензии одного инструмента. Самостоятельная публикация этой версии не выполнялась.
