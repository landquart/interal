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
'importieren':(74189,'port:de:prefix:direction:in',9254,'verb','lateinisch importare',[0],'Trade import only. Frozen and Duden explicit Latin importare from in- + portare, accepted noun Import confirms branch; not digital or supplementary readings.',['https://www.duden.de/rechtschreibung/importieren']),
'Konformität':(117284,'form:de:prefix:agreement:con',4420,'noun','conformitas',[0],'Conformity of behavior or thought; French conformité via conformitas and conformis. Existing konform agreement model anchors preformed donor rather than modifying current models.',['https://www.duden.de/rechtschreibung/Konformitaet']),
'passivisch':(622538,'pat:de:latin-pivot:passivus',8595,'adj','Substantiv Passiv',[0],'Frozen forms Passiv + -isch with grammatical exact Genus Verbi; existing passivus model and generic adjective anchor, not synonyms or a finance meaning.',['https://grammis.ids-mannheim.de/terminologie/183','https://www.duden.de/rechtschreibung/passivisch']),
'modern':(30753,'mod:de:latin-pivot:modernus',7642,'adj','lateinisch modernus',[0],'Contemporary adjective only in frozen slot0; explicitly from French moderne and Latin modernus, retaining the registered modernus branch. Not fashion, named historical epoch, or homographic decay verb.',['https://www.duden.de/rechtschreibung/modern_neu_modisch'])}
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
 assert z['reference']==ref and z['language']=='de' and z['whole_typed_model'] is None
 for j,x in enumerate(z['slots']):
  t,=[t for t in relevant if t['census_source_slot']==j]
  assert x['source']==t['source_key']==[S,line,j,d['source_sha256'],None] and x['glosses']==t['raw_glosses'] and x['status']=='undecided' and not x['holds']
 for t in layers:
  assert not c.execute("select 1 from "+t+" where json_extract(payload,'$.census_id')=?",(cid,)).fetchall(),(w,t)
 mdl,mh=p('model','id=?',(m,));_,a=anchor(f'et11:membership:{aid}',m)
 for q in z['all_prior_source_roles']:
  dd,dh=p(q['table'],'model=? AND reference=? AND reading=?',(m,ref,q['key']))
  assert dh==q['sha256'] and q['scope_only'] and 'hold' not in q['classification']
  if w=='passivisch':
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
    whole_frozen_article_formative_supported=len(slots)==len(z['slots']),whole_typed_head_all_editions=False,canonically_admitted=False,rank_records_preserved=rank,untouched_supplemental_slots=z['supplementary_slots'])
print(json.dumps(dict(schema='interal-d295-de-four-native-formation-scopes/1',db_SHA=D,native_receipt_SHA=sha(native),native_archive_SHA=S,documentary_routes_total=sum(len(x['new_full_formation_slots']) for x in out.values()),cases=out,shared_db_writes=0,admission_changes=0,frequency_changes=0),ensure_ascii=False,sort_keys=True,indent=2))
