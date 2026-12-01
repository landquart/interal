#!/usr/bin/env python3
"""Documentary diagnostic of new source occurrences, not independent gold."""
import json,sqlite3,hashlib,time
from pathlib import Path
R=Path(__file__).parent.resolve();O=R/'result'
# Explicit scoped decisions based on reopened original articles and external dictionary entries.
# This purposive diagnostic checks mechanisms, not a population-wide precision estimate.
CASES=[
('E:105271:796324','audi','слушать','de','Audienz','аудиенция','eligible','audi-','DE article explicitly documents audientia from audire; base retained.', [('de',105793,0)],[]),
('E:68199:1535400','scrib','писать','de','Postskriptum','постскриптум','eligible','skript-','DE article documents postscriptum from postscribere; scrib/script is the established supine alternation and sk is German spelling.', [('de',962492,0)],[]),
('E:23271:180682','ocul','глаз','en','morrow','завтрашний день','excluded',None,'Etymology from Old English morgen; no documented non-deformed ocul correspondence. Comparison graph cannot establish it.', [('ru',2183423,0)],['https://www.etymonline.com/word/morrow']),
('E:6157:76696','manu','рука','en','mango','манго (плод/дерево)','excluded',None,'Fruit etymology Portuguese manga from Tamil/Malay, unrelated to Latin manus. Do not exclude unrelated senses globally.', [('de',99135,0),('de',99135,1),('ru',99301,0)],['https://www.etymonline.com/word/mango']),
('E:6157:76709','manu','рука','es','mango','манго (плод/дерево)','excluded',None,'RAE distinguishes fruit from handle, mango¹ < manus; current local fruit article is unrelated. Handle remains a separate admissible sense.', [('ru',99308,0)],['https://dle.rae.es/mango']),
('E:6157:76707','manu','рука','it','mango','манго (плод/дерево)','excluded',None,'Treccani fruit/tree: English mango < Portuguese manga < Tamil. Not the manus branch.', [('ru',99309,0)],['https://www.treccani.it/vocabolario/mango/']),
('E:26501:367458','sal','соль','fr','causerie','беседа, болтовня','excluded',None,'TLFi documents causer + -erie; no salt component in this lexeme. Shared suffix is not the investigated root.', [('ru',36902,0)],['https://www.cnrtl.fr/etymologie/causerie']),
('E:26501:826251','sal','соль','ru','сосиска','небольшая варёная или жареная колбаска','unresolved','сос-','RU source explicitly gives saucisse < salsicia < salsus < sal. Need adjudication of sal → сос- as non-deformed; do not assess semantic closeness.', [('ru',153410,0)],[]),
('E:59411:1430452','pan','хлеб','de','Paniermehl','панировочные сухари','eligible','pan-','DE article: panieren + Mehl; Duden documents panieren < French paner < Latin panis. First model belongs to panieren, not an independent -mehl model.', [('de',62244,0)],['https://www.duden.de/rechtschreibung/panieren']),
('E:99290:750278','dent','зуб','fr','dentelle','кружево','eligible','dent-','RU article documents dent. Base dent is retained. Changed target meaning is irrelevant to eligibility.', [('ru',73846,0)],[]),
('E:3276:26142','son','звук','en','swan','лебедь','unresolved',None,'Only comparative reachability and no documented correspondence in local article. Do not accept or exclude solely from a proposed distant etymon.', [('ru',56996,0)],['https://www.etymonline.com/word/swan']),
('E:195725:294111','port','нести','fr','comporter','включать в себя, содержать','eligible','port-','RU article documents comporto from portare; port retained.', [('ru',1117866,1)],[]),
('E:64690:683675','nomin','имя','it','ignominioso','позорный, постыдный','eligible','nomin-','Treccani: ignominiosus; ignominia from in- and -gnomen, compositional form of nomen. Nomin- preserved.', [('ru',2387393,0)],['https://www.treccani.it/vocabolario/ignominioso/','https://www.treccani.it/vocabolario/ignominia/']),
('E:2405:83044','fac','делать','en','fetish','фетиш','unresolved','fet-','RU article documents fétiche < feitiço < facticius < facere. Need adjudication of fac → fet-; no semantic gate.', [('ru',2188534,0)],[]),
('E:121488:323745','spir','дышать','en','spiracle','дыхало (у китообразных)','eligible','spir-','RU source: spiraculum from spirare; spir retained.', [('ru',55791,1)],[]),
('E:679389:527370','senti','чувствовать','de','Konsens','согласие, единодушие','eligible','sens-','DE source: consensus ← consentire ← con + sentire; documented Latin participial stem sens-.', [('de',6207,0)],[])]
def main():
 p=O/'experimental-index.sqlite';d=sqlite3.connect(p);d.execute('pragma foreign_keys=on');d.execute('attach database ? as ru',(str(O/'support100/wiki-ru.sqlite'),));d.execute('attach database ? as de',(str(O/'support100/wiki-de.sqlite'),));d.execute('attach database ? as f',(str(O/'frame.sqlite'),));d.execute('create temp table old(id text primary key)');d.execute('insert into old select id from f.historical_anchor order by priority,id limit 54905');records=[]
 for cid,family,target,lang,word,meaning,status,form,reason,locs,urls in CASES:
  unit,lg,native=d.execute('select unit,language,word from candidate where id=?',(cid,)).fetchone();assert lg==lang;assert not d.execute('select 1 from old where id=?',(unit[2:],)).fetchone()
  locators=[]
  for ed,line,slot in locs:
   assert d.execute('select 1 from article_link where candidate=? and edition=? and line=?',(cid,ed,line)).fetchone()
   raw,sha=d.execute(f'select payload,raw_sha256 from {ed}.article where line=?',(line,)).fetchone();assert hashlib.sha256(raw).hexdigest()==sha;x=json.loads(raw);s=x['senses'][slot];assert x['lang_code']==lang
   locators.append({'edition':ed,'line':line,'slot':slot,'raw_sha256':sha,'glosses':s.get('glosses',[]),'etymology':x.get('etymology_texts',[])})
  row={'candidate':cid,'family':family,'target':target,'language':lang,'lemma':word,'meaning_ru':meaning,'decision':status,'correspondence':form,'rationale':reason,'locators':locators,'sources':urls,'authority':'assistant_documentary_diagnostic','canonical_id':None,'working_membership':False,'policy':'owner-2026-12-02-index'};records.append(row)
 with d:
  for r in records:
   i='stage64-diagnostic:'+r['candidate'];d.execute('insert into decision values (?,?,?,?,?,?,?,?,?,?)',(i,r['family'],r['language'],r['lemma'],r['meaning_ru'],r['authority'],r['decision'],None,0,json.dumps(r,ensure_ascii=False,sort_keys=True)));d.execute('insert into decision_candidate values (?,?)',(i,r['candidate']))
   for loc in r['locators']:d.execute('insert into decision_reading values (?,?,?,?)',(i,loc['edition'],loc['line'],loc['slot']))
  d.execute("update evidence_state set documentary_task_status='scoped_decision_available' where candidate in (select candidate from decision_candidate)")
 assert d.execute('pragma main.integrity_check').fetchone()==('ok',) and not d.execute('pragma main.foreign_key_check').fetchall()
 d.close();from collections import Counter
 out={'scope':'16 purposively selected newly processed candidate occurrences, not representative or independent test','counts':dict(Counter(r['decision'] for r in records)),'all_locators_verified':True,'records':records,'note':'Known family hypotheses only. These are source-scoped documentary decisions; no canonical membership/head/model fabricated. Uncertain correspondence and evidence cases remain unresolved.'}
 (O/'diagnostic-review.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(out['counts'])
if __name__=='__main__':main()
