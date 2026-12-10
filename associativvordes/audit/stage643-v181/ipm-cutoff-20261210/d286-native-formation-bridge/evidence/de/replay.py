import sqlite3,json,hashlib,sys
from pathlib import Path
src,native=map(Path,sys.argv[1:])
def H(x):return hashlib.sha256(x.encode()).hexdigest()
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
D='45c26961e37ba0a2232f918e2571dd8ba1b8739b099c2e56c56978d4a97a258d'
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
'Themavokal':('0b8a646323598d0ba1f77ebdeb550b24374271de78827c673a81a3d228285f55',86198,V,12683,'noun','Explicit Thema + phonetic Vokal; Duden vowel cross-reference is specifically verbal, not evidence for the entire noun/adjective extension of the frozen definition.'),
'Nasalvokal':('18aed0a4c334d7665ae37c1f37a474a22bc50d90830a1b15ba6ffc1c41d9267d',74028,V,12683,'noun','Explicit nasal adjective + phonetic Vokal; case-sensitive musical adjective anchor is not semantic parent.'),
'importorientiert':('04a1b2103e16d9755b30fd7d68996c32ea2ddf2811212a268b3c5b804c5a2192',629656,'port:de:prefix:direction:in',9254,'adj','V21 exact structural evidence: Import (trade) + orientiert, semantically locked to import of goods. Raw native article does not explicitly state the etymology; structural, not independently dated historical derivation.'),
'Monoflexion':('43f7d3eeafa42ed8f29beb81cbf3ff4cd49999b186124e4031febb1108833593',88159,'flex:de:latin-pivot:flexio',4291,'noun','Explicit mono- + grammatical Flexion, Duden independently separately lists grammatical/medical senses of Flexion and flexio donor. Orthopedic anchor not semantic parent.'),
'sensitiv':('5956268436a68823cfc2bdf61e4455ad5bc51385fe883370e5b3df5281d2b9a4',27984,'sent:de:latin-pivot:sensitivus',843,'adj','Duden direct French sensitif < medieval Latin sensitivus for over-sensitive adjective, no transfer to three supplementary glosses; existing Sensitivität is descendant not parent.')}
N=json.loads(native.read_bytes())
def anchor(i,m):
 d,s=p('membership','id=?',(i,))
 assert c.execute('select model_id from binding where membership_id=?',(i,)).fetchone()==(m,)
 return dict(scope=i,sense=d['sense'],name=d['word'],authority=d['authority'],gloss=d['gloss'],SHA=s,first=d['documented_first_component'])
out={}
for w,(cid,line,mi,aid,pos,reason) in refs.items():
 m=M+mi; ref=w+'\t'+pos
 z,zh=p(T,'id=?',(cid,)); n=N[str(line)]
 assert z['reference']==ref and z['language']=='de' and z['whole_typed_model'] is None and z['v181_whole_typed_model'] is None
 x,=z['slots']
 assert z['source_articles']==1 and x['source']==[S,line,0,n[0],None] and x['glosses']==n[-1][0] and x['status']=='undecided' and not x.get('model') and n[1:3]==[w,pos] and len(n[-1])==1
 q,=z['all_prior_source_roles'];d,dh=p(q['table'],'model=? AND reference=? AND reading=?',(m,ref,q['key']))
 assert dh==q['sha256'] and q['scope_only'] and not d['membership_admitted']
 f,=d['frozen_readings'];assert (f['frozen_head_line'],f['slot'],f['raw_sha256'],f['sense']['glosses'])==(line,0,n[0],x['glosses'])
 mdl,mh=p('model','id=?',(m,)); a=anchor('et11:membership:'+str(aid),m);assert a['authority']=='exact_confirmed_archive_scope'
 rank={}
 for r in R:
  pool,ph=p('stage643_current_recorded_pool','rank_table=? AND model=?',(r,m))
  entries=[v for v in pool['recorded_competitors'] if v[1] in (ref,w.lower())]
  assert entries,(w,r)
  rank[r]=dict(pool_SHA=ph,physical_entries=entries)
 matches={}
 for t in ('membership','intake_identity','residual','owner_model_resolution'):
  rr=[json.loads(v[0]) for v in c.execute("select payload from "+t+" where lower(json_extract(payload,'$.word'))=lower(?) or instr(lower(payload),?)>0",(w,'"'+w.casefold()+'"'))]
  if w=='sensitiv' and t=='membership':
   h,=rr;assert h['scope']==a['scope'] and h['word']=='Sensitivität' and w in h['reviewed_chain']
   matches[t]={'exact_target_head':0,'explicit_branch_witness':h['scope']}
  else:
   assert not rr,(w,t,len(rr)); matches[t]=0
 out[w]=dict(reference=ref,census=cid,census_SHA=zh,source_reading=x['source'],source_gloss=x['glosses'],source_etymology=n[3],
    target_model=m,model_SHA=mh,prior_role=q,active_anchor=a,anchor_is_semantic_base=(w=='importorientiert'),decision=reason,readings_are_entire_native_article=True,
    whole_head_all_edition_transfer=False,source_links=d['shared_base_sources']+d.get('additional_exact_source_locators',[]),untouched_supplemental_slots=z['supplementary_slots'],rank_records=rank,no_named_admissions=matches,canonically_admitted=False)
 if w=='sensitiv':assert len(z['supplementary_slots'])==3 and not n[3]
 elif w=='importorientiert':
  assert not n[3]
  ab=anchor('s642:membership:8bc74cad9e69a9fef9bdff847f5e958456d1fc17a78ff102642ef354a91a0a81',m); assert ab['name']=='Importverbot'
  out[w]['native_import_compound_precedent']=ab
 elif w=='Themavokal':
  assert 'Thema und Vokal' in n[3][0]
  out[w]['new_exact_registry_scope_restricted_to_definition']='theme vowel as root-to-stem formative; no new unrelated derivation'
 elif w=='Nasalvokal':assert 'nasal und dem Substantiv Vokal' in n[3][0]
 else:assert 'Flexion mit dem Derivatem' in n[3][0]
print(json.dumps(dict(schema='interal-d284-de-five-exact-native-formation-scopes/1',db_SHA=D,native_receipt_SHA=sha(native),native_archive_SHA=S,documentary_routes_total=5,cases=out,shared_db_writes=0,admission_changes=0,frequency_changes=0),ensure_ascii=False,sort_keys=True,indent=2))
