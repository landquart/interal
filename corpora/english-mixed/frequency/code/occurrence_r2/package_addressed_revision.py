#!/usr/bin/env python3
"""Package the R2 experiment and public, non-contextual validation artifacts only."""
import argparse,hashlib,json,shutil,zipfile
from pathlib import Path
import stage1_build as base

def p_i(n):return f'{n:,}'.replace(',',' ')
def get(p):return json.loads(p.read_bytes())
def run(w,fresh,basezip,out):
 c=get(w/'case-audit-public.json'); a=get(w/'application/application-proof.json'); v=get(w/'checked-delta/independent-ipm-verification.json');p=get(w/'checked-delta/public-profile-reproduction.json');i=get(w/'d415-r2-check.json');f=get(fresh);src=get(w/'evidence-sources.json'); st=get(w/'revised-counts/stage6-receipt.json')
 assert base.strong(basezip)=='85ff5cb324af319efbd7e1489c4bf9604229cb02ebc4c3f9cdb29b0ed139a6d8'
 assert c['exact_occurrence_patches_planned']==26 and a['all26_exact_addresses_applied_and_roundtripped'] and v['independent_readback_exact'] and p['public_R1_plus_R2_delta_reproduces_complete_R2_zstd_bytes'] and i['index_never_written'] and f['human_judgments_received'] is False
 assert base.strong(w/'revised-counts/stage6-receipt.json')==v['revised_reduction_receipt_sha256'] and p['sha256']==st['artifact_sha256']['profiles-by-genre-source.tsv.zst'] and i['verified_unique_D415_lexeme_meaning_records']==1748
 for x in c['cases_per_opaque_number_without_source_address']:assert set(x['sources'])<=set(src)
 out.mkdir(exist_ok=True,parents=True);qa=out/'qa';qa.mkdir(exist_ok=True)
 names=['english_mixed.lemma.cleaned_ipm6.json','accepted-headwords.tsv','accepted-lemma-pos.tsv','subcorpus-statistics.json']
 for n in names:assert base.strong(w/'revised-counts'/n)==st['artifact_sha256'][n];shutil.copyfile(w/'revised-counts'/n,out/n)
 safe={
   'case-audit-public.json':w/'case-audit-public.json',
   'exact-application-proof.json':w/'application/application-proof.json',
   'independent-ipm-verification.json':w/'checked-delta/independent-ipm-verification.json',
   'profile-reproduction.json':w/'checked-delta/public-profile-reproduction.json',
   'd415-readonly-r2.json':w/'d415-r2-check.json',
   'fresh-human-frame-lock.json':fresh,
   'evidence-sources.json':w/'evidence-sources.json',
   'locked-audit-receipt.json':w/'locked-audit-receipt.json',
   'revised-stage6-receipt.json':w/'revised-counts/stage6-receipt.json',
 }
 for n,inp in safe.items():shutil.copyfile(inp,qa/n)
 for n in ('release-delta-lemma-pos.tsv','release-delta-profiles.tsv'):shutil.copyfile(w/'checked-delta'/n,out/n);names.append(n)
 qa_files=['qa/'+n for n in safe]
 rows=['# Поштучные решения по исходной диагностике', '', 'Astra рассмотрела каждый адрес отдельно. Точный исходный спан, документ и обе лемматизации хранятся в закрытой ведомости под зафиксированными SHA. В этой версии приведены обезличенные №, грамматические метки и основания; исходных словосочетаний и адресов документов нет. D — основные 62 строгих несогласия, X — восемь проверенных расхождений расширенной пробы.', '',
 '| № | Различие | Было → модельный эталон | Итог | Уверенность | Основание |','|:--|:--|:--|:--|:--|:--|']
 axis={'boundary':'границы','lemma':'лемма','upos':'UPOS','both':'лемма и UPOS','extended_variant':'доп. проба'}
 kinds={'alternative':'допустимая альтернатива','reference_error':'ошибка модельного эталона','unresolved':'неразрешимо','experimental_regression':'отклонён ретеггинг','real_error':'исправлена ошибка'}
 for x in c['cases_per_opaque_number_without_source_address']:
    end=kinds[x['decision']]
    if x['released_candidate_changed']:
       end+=' → '+str(x['revised_UPOS'])
       if x['scope']=='contained_lexical_token_corrected_full_gold_span_still_differs':end+=' (только внутри исходного спана)'
    rs=x['reason_ru'].replace('|','/');rs+=' '+' '.join('['+s+']('+src[s]['url']+')' for s in x['sources'])
    rows.append(f"| {x['opaque_audit_id']} | {axis[x['difference_kind']]} | {x['base_UPOS'] or 'сегменты'} → {x['model_reference_UPOS']} | {end} | {'высокая' if x['confidence']=='high' else 'средняя'} | {rs} |")
 (out/'CASES_RU.md').write_text('\n'.join(rows)+'\n')
 srcsha=v['baseline']['sha256_primary_rank_json'];newsha=v['revised']['sha256_primary_rank_json'];D=v['IPM_invariant_D'];i0=i['baseline_and_revised_comparisons'];nd=v['delta'];before=v['baseline'];after=v['revised'];nref=f['actual_total_unique_documents'];fict=f['actual_unique_source_documents_by_genre']['fiction'];
 readme=f"""# Английская смешанная категория Интераля: экспериментальная ревизия R2

В R2 исправлены только адреса, отдельно проверенные Astra. Слова не переназначались на основании похожего написания, модель ELECTRA не применялась массово. Исходный R1, корпус, основная ветка, сайт и ассоциативный индекс не менялись.

## Что было исправлено

Из исходных 62 строгих разногласий: **23 ошибки, 22 допустимые альтернативы, 14 ошибок модельного эталона, 3 неразрешённых случая**. Из восьми отдельно проверенных расхождений дополнительной пробы: три ошибки исходного разбора исправлены, три ухудшающих предложения ELECTRA отклонены, одна допустимая альтернатива и один неразрешённый случай оставлены. [Все 70 решений](CASES_RU.md) можно проверить по отдельности. В одном сокращении исправлена часть речи уже существующего компонента; полная граница сокращения остаётся отличной от исходного рецензента.

Среди частых ложных срабатываний эталона были притяжательные и объектные местоимения, разница наречий и связок, а также герундиальные клаузы. Английские UD EWT/GUM помогли отличить их от ошибок самого корпуса. Ни номера документов, ни исходные реплики, ни точные адресные патчи в этот выпуск не включены, но каждая операция имеет точный ожидаемый старый токен и SHA в закрытом аудите.

## Фактический результат

| Показатель | R1 | R2 |
|---|---:|---:|
| Предварительно очищенный корпус | 50 000 000 | 50 000 000 |
| Документы | {p_i(a['old_document_count'])} | {p_i(a['old_document_count'])} |
| Полный знаменатель IPM | {p_i(D)} | {p_i(D)} |
| Подтверждённые употребления | {p_i(before['confirmed_occurrences'])} | {p_i(after['confirmed_occurrences'])} |
| Леммы | {p_i(before['accepted_lemmas'])} | {p_i(after['accepted_lemmas'])} |
| Пары лемма–UPOS | {p_i(before['lemma_pos_pairs'])} | {p_i(after['lemma_pos_pairs'])} |

Уточнено 26 токенов. Полностью воспроизведены и сверены {a['exact_affected_blocks_independently_replayed']} затронутых блоков (всего в них {p_i(a['replayed_accepted_document_totals']['documents'])} документов). Остальные {a['copied_unchanged_blocks']} блоков использованы неизменными и подтверждены хешами при сведении всех 544 блоков. Изменились {nd['global_lemma_pos_counts_changed']} глобальных строк «лемма–UPOS», {nd['genre_profile_rows_changed']} строк жанровых и {nd['source_profile_rows_changed']} строк источниковых частот. При независимом проходе сверены {p_i(v['independently_stream_checked_profile_rows']['revised'])} строк разрезов R2 и полное ранжирование. Восстановление полного файла жанров и источников из опубликованных R1 и дельты совпало побайтно.

D415: на чтение проверены 1 748 записей, включая 153 без семьи в рабочем реестре; остальная часть относится к 112 семьям. Письменные совпадения {p_i(i0['baseline_form'])} → {p_i(i0['candidate_form'])}, совпадения лемма+UPOS {p_i(i0['baseline_same_pos'])} → {p_i(i0['candidate_same_pos'])}; для {i['records_with_changed_existing_same_pos_frequency'].get('records_for_which_same_lemma_pos_global_count_changed',0)} записей поменялась частота соответствующей пары. Это не устанавливает тождество значения и не делает изменения в самом индексе.

## Приёмка и повторение

Открытые 800 контекстов теперь диагностические: никаких новых процентов приёмки по ним не выводилось. Отдельно заморожены {p_i(f['word_opportunities'])} новых контрольных позиций в {p_i(nref)} документах без пересечений с предыдущими проверками. Человеческих оценок ещё нет. Позиции из одного документа зависимы; художественный слой представлен {fict} документами и требует осторожности или отдельного расширения.

Основной новый JSON: `english_mixed.lemma.cleaned_ipm6.json`. SHA-256 R1: `{srcsha}`, R2: `{newsha}`. Таблицы `accepted-headwords.tsv` и `accepted-lemma-pos.tsv` полные. Большой файл разрезов не дублирован: его восстанавливают из `profiles-by-genre-source.tsv.zst` версии R1 и `release-delta-profiles.tsv` через приложенный `materialize_revised_profiles.py`; SHA полного R2 `{p['sha256']}`. Для всех файлов предусмотрен `SHA256SUMS`.
"""
 (out/'R2_RELEASE_RU.md').write_text(readme)
 shutil.copyfile(w/'materialize_revised_profiles.py',out/'materialize_revised_profiles.py')
 arr=sorted(names+qa_files+['CASES_RU.md','R2_RELEASE_RU.md','materialize_revised_profiles.py']); rec={n:base.strong(out/n) for n in arr}
 data={'edition':'R2 occurrence-only experimental revision; not linguistic acceptance','base_zip_sha256':base.strong(basezip),'IPM_denominator':D,'no_production_index_or_old_release_change':True,'exact_occurrence_corrections':26,'new_heldout_words_frozen_not_evaluated':f['word_opportunities'],'same_profile_by_delta_reconstruction':True,
       'revised_primary_json_sha256':newsha,'actual_r2_profiles_sha256':p['sha256'],'language_approval':'not certified','files_sha256':rec}
 base.put_json(out/'release-receipt.json',data); rec['release-receipt.json']=base.strong(out/'release-receipt.json')
 (out/'SHA256SUMS').write_text(''.join(f'{v}  {n}\n' for n,v in sorted(rec.items())))
 zip_name='Interal_EN_Mixed_English_Frequencies_R2.zip';z=out/zip_name;t=z.with_suffix('.part');stamp=(2026,12,20,0,0,0)
 with zipfile.ZipFile(t,'w') as zp:
   for n in sorted(set(rec)|{'SHA256SUMS'}):
     info=zipfile.ZipInfo(n,stamp);info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o644<<16
     with (out/n).open('rb') as src,zp.open(info,'w') as dst:shutil.copyfileobj(src,dst)
 with zipfile.ZipFile(t) as zp:
   assert set(zp.namelist())==set(rec)|{'SHA256SUMS'} and zp.testzip() is None
   for n,d in rec.items():
      with zp.open(n) as f0:assert hashlib.file_digest(f0,'sha256').hexdigest()==d
 t.replace(z);pz={'sha256':base.strong(z),'bytes':z.stat().st_size,'name':zip_name,'R1_zip_was_not_replaced':True,'entry_hashes_verified':len(rec)}
 base.put_json(out/'release-zip-check.json',pz);print(base.dump(pz),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('work','fresh','basezip','out'):p.add_argument('--'+n,type=Path,required=True)
 q=p.parse_args();run(q.work,q.fresh,q.basezip,q.out)
