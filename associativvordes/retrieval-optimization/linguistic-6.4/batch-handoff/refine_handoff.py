#!/usr/bin/env python3
"""Append documented scope refinements; keep all old labels and finite IDs unchanged."""
import collections, csv, gzip, hashlib, json, pathlib as P, sys
B,V,O=map(P.Path,sys.argv[1:]); O.mkdir(parents=True,exist_ok=True)
def sha(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def dump(p,v): p.write_text(json.dumps(v,ensure_ascii=False,indent=2,sort_keys=True)+'\n',encoding='utf-8')
prior=json.loads((V/'receipt.json').read_text())
for n,h in prior['files'].items(): assert sha(V/n)==h,n
rows=list(map(json.loads,(V/'review-ledger.jsonl').open())); assert len(rows)==len({r['scope_id'] for r in rows})==654
q=json.loads((V/'owner-questions-reviewed.json').read_text()); assert len(q)==24
E={x['evidence_id']:x for x in map(json.loads,gzip.open(B/'evidence-records.jsonl.gz','rt'))}; assert len(E)==8008
refs={
 'cresco':{'url':'https://thrax.mpiwg-berlin.mpg.de/mpiwg-mpdl-cms-web/lt/GetDictionaryEntries?language=lat&outputFormat=html&outputType=dictFull&outputType=morphCompact&query=cre%C5%BFcentem&queryDisplay=cre%C5%BFcen-tem','publisher':'Lewis & Short via MPIWG','finding':'cresco is an inchoative verb related to creo; the dictionary records crevi and cretum.'},
 'crementum':{'url':'https://atlas.perseus.tufts.edu/dictionaries/entry/urn%3Acite2%3Ascaife-viewer%3Adictionary-entries.atlas_v1%3Alat.ls.perseus-eng2-n11531/','publisher':'Lewis & Short via Scaife ATLAS','finding':'Latin crementum is explicitly derived from cresco.'},
 'incrementum':{'url':'https://cld.bbaw.de/lemma/lat/incrementum','publisher':'Lewis & Short via CLD','finding':'Latin incrementum is assigned to incresco.'},
 'incrementare':{'url':'https://www.treccani.it/vocabolario/incrementare/','publisher':'Treccani','finding':'Italian incrementare continues Late Latin incrementare derived from incrementum.'},
 'tradere':{'url':'https://www.treccani.it/vocabolario/tradere/','publisher':'Treccani','finding':'Latin tradere contains trans- and dare.'},
 'traditio':{'url':'https://www.treccani.it/vocabolario/tradizione/','publisher':'Treccani','finding':'Italian tradizione comes from Latin traditio, itself a derivative of tradere.'},
 'estradizione':{'url':'https://www.treccani.it/vocabolario/estradizione/','publisher':'Treccani','finding':'Italian estradizione is from French extradition formed from Latin ex- and traditio.'},
 'mensura':{'url':'https://atlas.perseus.tufts.edu/dictionaries/entry/urn%3Acite2%3Ascaife-viewer%3Adictionary-entries.atlas_v1%3Alat.ls.perseus-eng2-n28711/','publisher':'Lewis & Short via Scaife ATLAS','finding':'mensura is from metior.'},
 'metior':{'url':'https://atlas.perseus.tufts.edu/dictionaries/entry/urn%3Acite2%3Ascaife-viewer%3Adictionary-entries.atlas_v1%3Alat.ls.perseus-eng2-n28947/','publisher':'Lewis & Short via Scaife ATLAS','finding':'metior has the participle mensus.'},
 'quaero':{'url':'https://cld.bbaw.de/lemma/lat/quaero','publisher':'Lewis & Short via CLD','finding':'Latin quaero has documented forms involving quaesit-.'},
 'tessere':{'url':'https://www.treccani.it/vocabolario/tessere/','publisher':'Treccani','finding':'Italian tessere is from Latin texere.'},
 'tessile':{'url':'https://www.treccani.it/vocabolario/tessile/','publisher':'Treccani','finding':'Italian tessile is derived from tessere.'},
 'tessuto':{'url':'https://www.treccani.it/vocabolario/tessuto_res-6837f05e-e8ab-11eb-94e0-00271042e8d9/','publisher':'Treccani','finding':'tessuto is a masculine noun from the past participle of tessere; its textile sense is explicitly listed.'},
 'iudex':{'url':'https://www.treccani.it/vocabolario/giudice/','publisher':'Treccani','finding':'iudex, iudicis is a compound of ius and the stem of dicere.'},
 'iudicium':{'url':'https://www.treccani.it/vocabolario/giudizio/','publisher':'Treccani','finding':'giudizio continues iudicium, derived from iudex.'},
 'iudiciarius':{'url':'https://www.treccani.it/vocabolario/giudiziario/?search=giudizi%C3%A0rio','publisher':'Treccani','finding':'giudiziario continues Latin iudiciarius.'},
 'italian-z':{'url':'https://accademiadellacrusca.it/it/consulenza/presenza-di-doppia-zeta-di-fronte-a-i--vocale/193','publisher':'Accademia della Crusca','finding':'In learned Italian words, written z before i+vowel corresponds to Latin t, ct, pt before i+vowel; orthographic single z does not show gemination. This evidence does not alone identify a productive modern root.'},
}
for x in refs.values():
    x['accessed']='2026-12-02';x['statement_sha256']=hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
changes={
 'Q02':('cresc → cre','Лат. crementum образовано от cresco; incrementum — от incresco, decrementum — от decrescere. Допустимо ли cre- в этих дериватах для cresc-?','Скорее включить: документирована историческая основа. Родство cresco с creo не требует объединять нормативные семьи.',['cresco','crementum','incrementum','incrementare']),
 'Q03':('da → dit / dic / diz','Лат. tradere = trans + dare; traditio от tradere. Допустимы ли формы dit- (EN), dic- (ES), diz- (IT) для da-?','Скорее включить при признании исторического изменения; trad-/tradit- целиком не является da-. Не путать исп. dic- в tradición с dicere.',['tradere','traditio','estradizione','italian-z']),
 'Q08':('mer → mens- / mes- / mis- / meas-; mensur- и варианты','Лат. metior, mensus → mensura; современные формы measure, mesure, misura, mensura. Допустимо ли соответствие mer- в этой ветви, или выделить mensur- с вариантами?','Рекомендую выделить mensur- как самостоятельную производящую основу, если она признана нормативной; -ur- исторически словообразовательный материал. Не считать все написания автоматически одной основой.',['mensura','metior']),
 'Q09':('quis → quest / cuest / quêt','Quaerere с основой quaesit-; ветви quaesta и quaestio дали quest-, cuest-, quêt-. Сохранять эту ветвь в quis- или выделить quest-?','Историческая связь установлена. Сокращение quaesit- не создаёт независимый корень автоматически; решение о нормативном разграничении требуется отдельно.',['quaero']),
 'Q18':('tex → tess','Ит. tessile от tessere, tessuto — лексикализованное существительное «ткань», оба восходят к texere. Допустимо ли tess-?','Рекомендую включить оба чтения. Обычное грамматическое причастие отдельно не учитывать.',['tessere','tessile','tessuto']),
 'Q20':('dic → diz; judic → giudiz','Лат. iudex, iudicis — сложение ius и основы dicere; iudicium/iudiciarius → giudizio/giudiziario. Оставить также dic- или только judic-?','Предпочтительно judic- как самостоятельная производящая основа. Исторический компонент dic- документирован, поэтому дополнительное членство зависит от допустимости именно diz-.',['iudex','iudicium','iudiciarius']),
}
for k,(form,question,recommendation,source_ids) in changes.items():
    q[k].update(final_correspondence=form,final_question=question,final_recommendation=recommendation,additional_verified_sources=source_ids)
for k in ('Q05','Q07','Q10','Q11','Q12','Q13','Q15','Q16','Q19','Q21','Q22','Q23'):
    q[k]['boundary_note']='Итальянское z может отражать историческое слияние согласных основы с материалом суффикса. Форма приводится для исторического соответствия, а не как автоматически выделенная современная морфема.'
    q[k]['additional_verified_sources']=['italian-z']
# Preserve scope-specific exact references, including the archival reading, even in grouped output.
selected=[r for r in rows if r['owner_question']]; assert len(selected)==87
assert set(r['scope_id'] for r in selected)=={i for g in q.values() for i in g['scope_ids']}
for r in selected:
    assert r['status']=='owner_boundary_question'
    assert r['exact_reading_refs'] and r['historical_witness_refs']
    assert all(v in E for v in r['exact_reading_refs']+r['historical_witness_refs'])
    assert r['membership_decision']=='unchanged_unresolved'
    assert r['archival_role']=='derivative' or (r['scope_id']=='et11:membership:12033' and r['proposed_role']=='lexical_noun')

def field(g,n,old): return g.get('final_'+n,g.get('revised_'+n,g.get(n,old)))
with (O/'owner-review-groups.tsv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f,delimiter='\t');w.writerow(['Группа','Семья','Слова (язык)','Соответствие','Вопрос','Рекомендация','Решение владельца'])
    for k,g in sorted(q.items()):
        xs=[r for r in selected if r['owner_question']==k];w.writerow([k,xs[0]['family_id'].split(':')[-1],'; '.join(r['language']+': '+r['word'] for r in xs),field(g,'correspondence',' / '.join(sorted(set(r['proposed_correspondence'] for r in xs)))),field(g,'question',''),field(g,'recommendation',''),''])
with (O/'owner-review.tsv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f,delimiter='\t');w.writerow(['Группа','Семья','Язык','Слово','Значение (архив)','ID','Соответствие для проверки','Вопрос','Рекомендация','Решение владельца'])
    for r in sorted(selected,key=lambda x:(x['owner_question'],x['language'],x['word'])):
        g=q[r['owner_question']];w.writerow([r['owner_question'],r['family_id'].split(':')[-1],r['language'],r['word'],r['gloss'],r['scope_id'],field(g,'correspondence',r['proposed_correspondence']),field(g,'question',''),field(g,'recommendation',''),''])
dump(O/'questions.json',q);dump(O/'source-refinements.json',refs)
dump(O/'scope-evidence.json',[{k:r[k] for k in ('scope_id','family_id','language','word','gloss','pos','lexeme_id','sense_id','archival_role','proposed_role','owner_question','exact_reading_refs','historical_witness_refs','explicit_paths')} for r in selected])
receipt={'schema':'stage64-owner-handoff-refinement/1','review_ledger_sha256':sha(V/'review-ledger.jsonl'),'prior_receipt_sha256':sha(V/'receipt.json'),'reviewed_records':len(rows),'groups':len(q),'question_records':len(selected),'status_counts':dict(collections.Counter(r['status'] for r in rows)),'refined_groups':sorted(changes),'source_statements':len(refs),'prior_decisions_preserved':True,'new_memberships':0,'scientific_acceptance':False,'stage64_complete':False,'production_changed':False,'files':{p.name:sha(p) for p in O.iterdir() if p.is_file() and p.name!='receipt.json'}}
dump(O/'receipt.json',receipt);print(json.dumps(receipt,ensure_ascii=False,indent=2))
