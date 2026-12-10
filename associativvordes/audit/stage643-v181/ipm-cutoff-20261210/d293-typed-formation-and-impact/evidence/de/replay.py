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
LOC='loc:de:latin-pivot:localis'; REG='reg:de:latin-pivot:regio'; NEG='neg:de:latin-pivot:negativus'; UNI='form:de:compound:uni'
refs={
'Nachtlokal':(22352,LOC,6137,'noun','Nacht und Lokal','Actual noun Lokal is night venue (Duden), not the anchor adjective lokal as a synonym. Noun and adjective converge on lexical localis.',['https://www.duden.de/rechtschreibung/Nachtlokal']),
'Lokalrunde':(696390,LOC,6137,'noun','Lokal und Runde','Treating all people present in a venue to a drink, using noun Lokal; not a geographical round. Existing adjective lokal is branch anchor only, not semantic parent.',['https://www.duden.de/rechtschreibung/Lokalrunde']),
'transregional':(62236,REG,12928,'adj','regional (die Region betreffend)','Crossing regional borders; explicit trans + already formed regional. Family-relative first carrier remains regio, and an exclusive national coining claim is not needed.',['https://perspectivia.net/servlets/MCRFileNodeServlet/pnet_derivate_00000877/All%20Things%20Transregional%20Final%20einzeln.pdf#page=77']),
'nichtnegativ':(126879,NEG,8071,'adj','nicht und dem Adjektiv negativ','Numerical nonnegative (positive or zero), not evaluative negative. Same negativus constituent proven independently for the numeric adjective; former admitted general adjective is branch anchor only.',['https://www.duden.de/rechtschreibung/negativ']),
'Uniformität':(723123,UNI,4424,'noun','uniform mit dem Derivatem','Exact equal shape/form reading. German uniform+-ität and French uniformité/Latin uniformitas both retain preformed uniformis, with uni-forma first family-facing carrier. Existing noun Uniform in clothing sense is branch anchor only, not the parent.',['https://www.duden.de/rechtschreibung/Uniformitaet','https://www.duden.de/rechtschreibung/uniform'])}
raw=json.loads(native.read_bytes()); assert raw['source_SHA']==S
def anchor(scope,model):
 a,ah=p('membership','id=?',(scope,))
 assert a['documented_model']==model and c.execute('select model_id from binding where membership_id=?',(scope,)).fetchone()==(model,)
 return a,{'scope':scope,'sense':a['sense'],'name':a['word'],'gloss':a['gloss'],'first':a['documented_first_component'],'SHA':ah}
out={}
for w,(line,mi,aid,pos,lit,why,links) in refs.items():
 m=M+mi; ref=w+'\t'+pos; d=raw['articles'][str(line)]
 assert d['word']==w and d['pos']==pos and any(lit in txt for txt in d['etymology'])
 t,=[t for t in d['targets'] if t['reference']==ref]
 cid=t['census'];z,zh=p(T,'id=?',(cid,));x,=z['slots']
 assert z['reference']==ref and z['language']=='de' and z['whole_typed_model'] is None and not z['supplementary_slots'] and x['status']=='undecided' and not x['holds']
 assert x['source']==t['source_key']==[S,line,0,d['source_sha256'],None] and x['glosses']==t['raw_glosses']
 mdl,mh=p('model','id=?',(m,));_,a=anchor(f'et11:membership:{aid}',m)
 for q in z['all_prior_source_roles']:
  dd,dh=p(q['table'],'model=? AND reference=? AND reading=?',(m,ref,q['key']))
  assert dh==q['sha256'] and q['scope_only'] and not dd['membership_admitted'] and 'hold' not in q['classification']
  ff,=dd['frozen_readings'];assert (ff['frozen_head_line'],ff['slot'],ff['raw_sha256'],ff['sense']['glosses'])==(line,0,d['source_sha256'],x['glosses'])
  links=links+dd.get('shared_base_sources',[])+dd.get('additional_exact_source_locators',[])
 rank={}
 for r in R:
  pool,ph=p('stage643_current_recorded_pool','rank_table=? AND model=?',(r,m))
  entries=[v for v in pool['recorded_competitors'] if v[1] in (ref,w.lower())]
  rank[r]=dict(pool_SHA=ph,physical_entries=entries)
 assert not c.execute("select id from membership where language='de' and json_extract(payload,'$.word')=?",(w,)).fetchall()
 o=dict(reference=ref,census=cid,census_SHA=zh,source_reading=x['source'],source_gloss=x['glosses'],source_compounding=d['etymology'],new_full_formation_slots=[0],decision=why,
    proposed_model=m,model_SHA=mh,existing_model_anchor=a,source_links=list(dict.fromkeys(links)),prior_roles=z['all_prior_source_roles'],
    whole_frozen_article_formative_supported=True,whole_typed_head_all_editions=False,canonically_admitted=False,rank_records_preserved=rank)
 if w=='nichtnegativ':
  scope='s642:membership:56bbfd1112b7ae010ef7887a80eb847cf906e3ad39ee8d7d708ce1c0444dcd4f'
  d0,an=anchor(scope,m); assert an['name']=='Negativzins';o['specialist_parallel']=an
 out[w]=o
print(json.dumps(dict(schema='interal-d291-de-five-disjoint-native-formation-scopes/1',db_SHA=D,native_receipt_SHA=sha(native),native_archive_SHA=S,documentary_routes_total=len(out),cases=out,shared_db_writes=0,admission_changes=0,frequency_changes=0),ensure_ascii=False,sort_keys=True,indent=2))
