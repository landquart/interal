#!/usr/bin/env python3
"""Compact Russian release documentation from verified results, with no raw sources or positions."""
import argparse,hashlib,json
from pathlib import Path

def ru(v):
    return f"{v:,}".replace(',', ' ') if isinstance(v,int) else str(v).replace('.',',')
def load(p):return json.loads(p.read_bytes())
def main():
    a=argparse.ArgumentParser()
    for k in ('stage6','stage7','package','stage2-check','focused-tests','out'):a.add_argument('--'+k,type=Path,required=True)
    q=a.parse_args();d=load(q.stage6/'stage6-receipt.json'); s=load(q.stage7/'mechanical-and-blind.json')
    r=load(q.package/'release-receipt.json'); z=load(q.package/'release-zip-check.json');f=load(q.stage7/'rebuild-provenance.json');ix=load(q.stage7/'production-coverage.json');dev=load(q.stage7/'development-coverage.json')
    c=load(q.stage2_check);t=load(q.focused_tests); gate=s['linguistic_holdout']
    assert f['mismatches']==0 and s['independent_mechanical_replay']=='passed' and s['missing_records']==s['unexplained_arithmetic_differences']==0
    assert hashlib.file_digest((q.package/z['name']).open('rb'),'sha256').hexdigest()==z['sha256']
    sc=gate['scores']['corrected:corpus']; scores=[]
    for field,name,goal in [('lemma','Лемма',99),('upos','UPOS',98)]:
        row=sc[field];low,high=row['wilson95']
        scores.append(f"| {name} | {ru(row['agree'])} / {ru(row['total'])} | {ru(row['percent'])}% | {ru(low)}–{ru(high)}% | ≥{goal}% |")
    status=r['linguistic_gate']
    text=f"""# Английская смешанная категория Интераля

Экспериментальный частотный список. Расчёт, воспроизведение и арифметический контроль пройдены. Статус лингвистической приёмки: `{status}`. Сайт и ассоциативный индекс не менялись.

## Данные и итог

- **{ru(c['clean_words'])}** предварительных слов после очистки, **{ru(c['documents'])}** документов, **{ru(c['blocks'])}** блоков. Восьми жанрам вручную не меняли вес.
- Полный знаменатель после токенизации и исключения PUNCT / SYM: **{ru(d['denominator'])}**. Подтверждённый числитель: **{ru(d['confirmed_numerator'])}** употреблений. Отфильтрованные или неизвестные употребления не удаляются из знаменателя.
- **{ru(d['accepted_headwords'])}** лемм, **{ru(d['lemma_pos_pairs'])}** пар «лемма — часть речи», **{ru(d['confirmed_singletons'])}** подтверждённых единичных лемм, **{ru(s['recomputed_patches'])}** воспроизведённых точных контекстных исправлений.
- IPM = подтверждённое число употреблений / полный знаменатель × 1 000 000; округление до 6 знаков только на выходе. Основной JSON использует самое частотное из подтверждённых UPOS. Объединённые числа по омографическим частям речи не присваиваются одному значению.

## Приёмка

Повторный независимый контроль: {ru(s['blocks_checked'])} блоков, {ru(s['valid_ids'])} уникальных документов, {ru(s['counts_and_IPM_by_subcorpus_checked'])} частот по каждому источнику и жанру, 0 потерянных записей и 0 расхождений. Второй расчёт с чистой базой воспроизвёл те же байты у **{ru(f['exact_release_files_reproduced'])}** итоговых файлов. Выполнено {ru(t['passed_suites'])} коротких регрессионных наборов. Заморозка входов воспроизводит утверждённые границы корпуса; повторно проверенная арифметика не подменяет собой человеческую лингвистическую приёмку.

Слепая оценка на {ru(gate['reviewed_contexts'])} закрытых контекстах; 95% интервалы Уилсона приближённые, отражают счёт согласия с модельной, а не с человеческой разметкой.

| Метрика | Совпало | Точность | 95% интервал | Цель |
|---|---:|---:|---:|---:|
{chr(10).join(scores)}

Человеческий эталон отсутствует, поэтому экспериментальную версию не подключаем автоматически. Отдельно проверены частотные слои, расхождения анализаторов, чувствительность IPM к исключению каждого жанра и совместимость по записанным формам. Опубликованный индекс и снимок D415 сравнивались только на чтение; когда у найденного совпадения нет совместимого UPOS или идентификатора значения, это не означает доказанную связь.

## Файлы

- `english_mixed.lemma.cleaned_ipm6.json`: список для одной смешанной категории.
- `accepted-headwords.tsv`: абсолютные числа, полная сумма по лемме, выбранная часть речи и её IPM.
- `accepted-lemma-pos.tsv`: все подтверждённые пары, с частотами для каждой.
- `profiles-by-genre-source.tsv.zst`: разрезы по каждому источнику и жанру.
- `qa/`: происхождение корпуса, версии анализаторов, контрольная выборка, расчётная воспроизводимость и устойчивость. Только агрегаты; без личных путей, исходных текстов, меток по документам или контекстов.

SHA очищенного манифеста: `{c['locked_clean_manifest_sha256']}`. ZIP `{z['name']}`, SHA-256 `{z['sha256']}`; для содержимого — `SHA256SUMS`.

## Правила повторного расчёта

Код использует Python 3.12 и CPU. Источники и версии закреплены в реестрах. Аннотация возобновляется по хешам точного корпуса и источников на уровне документов и блоков. Словарный слой использует Open English WordNet, UniMorph, UD EWT и утверждённый английский снимок Wiktionary (Kaikki/Wiktextract). Wiktextract подтверждает дополнительные заголовки и не меняет грамматическое решение. Публикуются только расчётные таблицы и агрегированная документация. Корпусные тексты, позиции и контексты проверки не следует приносить в публичную ветку.

Сохраняется установленный в Интерале вес смешанной категории. Никаких изменений в ассоциативном индексе, production-конфигурации или текущих списках этот выпуск не вносит.
"""
    q.out.write_text(text)
    print(json.dumps({'report_sha256':hashlib.file_digest(q.out.open('rb'),'sha256').hexdigest(),'read_only_index_sources':[ix['source_kind'],dev['source_kind']]}))
if __name__=='__main__':main()

