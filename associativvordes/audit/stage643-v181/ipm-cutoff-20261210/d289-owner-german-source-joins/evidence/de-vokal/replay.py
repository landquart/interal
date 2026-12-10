import sqlite3,json,hashlib,sys
from pathlib import Path
src,native=map(Path,sys.argv[1:])
def H(x):return hashlib.sha256(x.encode()).hexdigest()
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
D='70fcf602e58bd8f3dca46d5922677fda205d36faade1c14a283820fb90c45a5a'
D=sha(src)  # Outer apply enforces exact parent pins.
c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
def p(t,w,args):
 x,=c.execute('select payload from '+t+' where '+w,args).fetchone()
 return json.loads(x),H(x)
S='3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe'
T='stage643_v181_reconciled_census'
R=('stage643_model_rank','stage643_working_rank')
M='stage643:model:'
V='voc:de:latin-pivot:uocalis'
refs={
'Vollvokal':('2713c67762846e3735434669f9eff35de6347fb5b115aa9f04f25a1747628739',423693, 'voll und Vokal','Full/stressable vowel; IDS distinguishes stressed and unstressed full vowels. Do not equate full vowel with obligatory stress.',['https://grammis.ids-mannheim.de/kontrastive-grammatik/3583']),
'Vokalwechsel':('5afa5ba4f588d17edac86bf6398ca4da88646b4a12e969ce39a27f75a8e185ac',430877,'Vokal und Wechsel','Morphological alternation of a vowel only, not a vocal register, singing, or supposed music sense.',['https://grammis.ids-mannheim.de/progr%40mm/4119']),
'Sprossvokal':('7ab5f391230ac78f32b776235916d3e1d37f48770d47b3bb7c2156121170bf7c',684466,'sprossen und dem Substantiv Vokal','Epenthetic vowel inserted between consonants, not a separate musical product.',[]),
'Zentralvokal':('9b5f376fb3f1e7da8e609a4aad0895fe9a2fb12ddbe745b78898663d67bf766a',88916,'zentral und dem Substantiv Vokal','Schwa-centered reading at the frozen slot; IDS gives Zentralvokal as another designation of [ə]. Do not identify all central vowels with schwa.',['https://grammis.ids-mannheim.de/terminologie/237']),
'Kurzvokal':('ce1634e9970d539c5b85f0e97f4672248578de876badf88152be38093233582b',74032,'kurz und Vokal','Relatively short-duration vowel.',[]),
'Langvokal':('ffd9682dfe2324ccc41fcbbba26a0bf2d01a424d19f6b62d58cc366e9afaebcd',74033,'lang und dem Substantiv Vokal','Relatively long-duration vowel.',[])}
N=json.loads(native.read_bytes())
m=M+V
mdl,mh=p('model','id=?',(m,))
a,ah=p('membership','id=?',('et11:membership:12683',))
assert a['word']=='vokal' and a['documented_model']==m and a['documented_first_component']=='-alis'
assert c.execute('select model_id from binding where membership_id=?',(a['scope'],)).fetchone()==(m,)
out={}
for w,(cid,line,fragment,why,extra) in refs.items():
 ref=w+'\tnoun'; z,zh=p(T,'id=?',(cid,)); n=N[str(line)]; x,=z['slots']
 assert z['reference']==ref and z['language']=='de' and z['whole_typed_model'] is None and not z['supplementary_slots'] and n[1:3]==[w,'noun']
 assert len(n[-1])==1 and fragment in n[3][0]
 assert x['source']==[S,line,0,n[0],None] and x['glosses']==n[-1][0] and x['status']=='undecided'
 q,=z['all_prior_source_roles'];d,dh=p(q['table'],'model=? AND reference=? AND reading=?',(m,ref,q['key']))
 assert dh==q['sha256'] and q['scope_only'] and not d['membership_admitted']
 f,=d['frozen_readings'];assert (f['frozen_head_line'],f['slot'],f['raw_sha256'],f['sense']['glosses'])==(line,0,n[0],x['glosses'])
 rank={}
 for r in R:
  pool,ph=p('stage643_current_recorded_pool','rank_table=? AND model=?',(r,m))
  entries=[v for v in pool['recorded_competitors'] if v[1] in (ref,w.lower())]
  assert entries,(w,r)
  rank[r]=dict(pool_SHA=ph,physical_entries=entries)
 assert not c.execute("select id from membership where language='de' and json_extract(payload,'$.word')=?",(w,)).fetchall()
 out[w]=dict(reference=ref,census=cid,census_SHA=zh,source_reading=x['source'],source_gloss=x['glosses'],source_compounding=n[3][0],decision=why,
   target_model=m,model_SHA=mh,prior_role=q,active_anchor={'scope':a['scope'],'word':a['word'],'first':a['documented_first_component'],'SHA':ah},
   actual_parent='phonetic German Vokal from Latin vocalis (littera), not the admitted German musical adjective as semantic parent',
   whole_frozen_article_formative_supported=True,whole_typed_head_all_editions=False,canonically_admitted=False,rank_records=rank,
   source_links=list(dict.fromkeys(d['shared_base_sources']+d['additional_exact_source_locators']+extra)))
print(json.dumps(dict(schema='interal-d288-de-six-phonetic-native-formation-scopes/1',db_SHA=D,native_receipt_SHA=sha(native),native_archive_SHA=S,documentary_routes_total=len(out),cases=out,shared_db_writes=0,admission_changes=0,frequency_changes=0),ensure_ascii=False,sort_keys=True,indent=2))
