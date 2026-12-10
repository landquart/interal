import sqlite3,json,hashlib,sys
from pathlib import Path
src,native=map(Path,sys.argv[1:])
def H(x):return hashlib.sha256(x.encode()).hexdigest()
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
D='immutable_exact_row_hashes_and_parent_workflow'
c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
def p(t,w,args):
 x,=c.execute('select payload from '+t+' where '+w,args).fetchone()
 return json.loads(x),H(x)
S='3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe'
T='stage643_v181_reconciled_census'
R=('stage643_model_rank','stage643_working_rank')
M='stage643:model:'
refs={
'bistabil':(30659,'st:de:latin-pivot:stabilis',11152,'adj','lateinisch stabilis',[0],'Exact technical two stable states; bi- overlays already formed stabilis, not root formative or stabulum contrast.',['https://www.duden.de/rechtschreibung/stabil']),
'aktivisch':(422551,'ag:de:iv',1563,'adj','Substantiv Aktiv',[0],'Explicit grammar Aktīv/grammar voice + -isch; prior exact Duden trace and Latin activus retained. Distinguish from human activity and chemistry Activation technical words; admitted active adjective not semantic noun parent.',['https://www.duden.de/rechtschreibung/aktivisch','https://grammis.ids-mannheim.de/vggf/2236?termini=term']),
'Action':(684476,'ag:de:latin-pivot:actio',1561,'noun','lateinische Wort actio',[0,1],'Direct Anglo-French borrowing chain independently assigned by Duden to both exciting narrative/action and colloquial bustle. Separate legal noun [2] remains untouched; direct Latin Actio is not German Action evidence. Borrowed pronunciation not asserted equivalent to Aktion or as proof of admissibility.',['https://www.duden.de/rechtschreibung/Action','https://www.duden.de/rechtschreibung/Aktion','https://www.duden.de/rechtschreibung/Actio'])}
raw=json.loads(native.read_bytes()); assert raw['source_SHA']==S
def anchor(scope,model):
 a,ah=p('membership','id=?',(scope,))
 assert a['documented_model']==model and c.execute('select model_id from binding where membership_id=?',(scope,)).fetchone()==(model,)
 return a,{'scope':scope,'sense':a['sense'],'name':a['word'],'gloss':a['gloss'],'first':a['documented_first_component'],'SHA':ah}
out={}
layers=[t for t, in c.execute("select name from sqlite_master where type='table' and name like '%formation_scope_overlay' order by name")]
for w,(line,mi,aid,pos,lit,slots,why,links) in refs.items():
 m=M+mi; ref=w+'\t'+pos; d=raw['articles'][str(line)]
 assert d['word']==w and d['pos']==pos and any(lit in txt for txt in d['etymology'])
 relevant=[i for i in d['targets'] if i['reference']==ref];cid,={x['census'] for x in relevant}
 z,zh=p(T,'id=?',(cid,))
 assert z['reference']==ref and z['language']=='de' and z['whole_typed_model'] is None and not z['supplementary_slots']
 for j,x in enumerate(z['slots']):
  t,=[t for t in relevant if t['census_source_slot']==j]
  assert x['source']==t['source_key']==[S,line,j,d['source_sha256'],None] and x['glosses']==t['raw_glosses'] and x['status']=='undecided' and not x['holds']
 for t in layers:
  assert not c.execute("select 1 from "+t+" where json_extract(payload,'$.census_id')=?",(cid,)).fetchall(),(w,t)
 mdl,mh=p('model','id=?',(m,));_,a=anchor(f'et11:membership:{aid}',m)
 for q in z['all_prior_source_roles']:
  dd,dh=p(q['table'],'model=? AND reference=? AND reading=?',(m,ref,q['key']))
  assert dh==q['sha256'] and q['scope_only'] and 'hold' not in q['classification']
  if w=='aktivisch':
   ff,=dd['frozen_source_proofs']; assert ff['line']==line and ff['raw_sha256']==d['source_sha256'] and dd['base_proof']['scope']==a['scope']
   links+= [x['url'] for x in dd['source_proofs']]
  else:
   ff,=dd['frozen_readings']; assert ff['frozen_head_line']==line and ff['raw_sha256']==d['source_sha256'] and ff['slot']==0
   links+=dd['shared_base_sources']
 rank={}
 for r in R:
  pool,ph=p('stage643_current_recorded_pool','rank_table=? AND model=?',(r,m))
  entries=[v for v in pool['recorded_competitors'] if v[1] in (ref,w.lower())]
  rank[r]=dict(pool_SHA=ph,physical_entries=entries)
 assert not c.execute("select id from membership where language='de' and json_extract(payload,'$.word')=?",(w,)).fetchall()
 out[w]=dict(reference=ref,census=cid,census_SHA=zh,source_readings=[z['slots'][j]['source'] for j in slots],source_glosses=[z['slots'][j]['glosses'] for j in slots],
    source_compounding=d['etymology'],new_full_formation_slots=slots,unmodified_slots=sorted(set(range(len(z['slots'])))-set(slots)),decision=why,
    proposed_model=m,model_SHA=mh,existing_model_anchor=a,source_links=list(dict.fromkeys(links)),prior_roles=z['all_prior_source_roles'],prior_overlay_match_count=0,
    whole_frozen_article_formative_supported=len(slots)==len(z['slots']),whole_typed_head_all_editions=False,canonically_admitted=False,rank_records_preserved=rank)
print(json.dumps(dict(schema='interal-d294-de-four-native-ag-st-formation-scopes/1',db_SHA=D,native_receipt_SHA=sha(native),native_archive_SHA=S,documentary_routes_total=sum(len(x['new_full_formation_slots']) for x in out.values()),cases=out,shared_db_writes=0,admission_changes=0,frequency_changes=0),ensure_ascii=False,sort_keys=True,indent=2))
