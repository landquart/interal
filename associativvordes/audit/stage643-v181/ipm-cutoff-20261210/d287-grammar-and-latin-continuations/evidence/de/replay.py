import sqlite3,json,hashlib,sys
from pathlib import Path
src,native=map(Path,sys.argv[1:])
def H(x):return hashlib.sha256(x.encode()).hexdigest()
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
D='dbf7152b4bed410db5e79212f2f18f799c0d2502031a0aee7defc43205605660'
D=sha(src)  # Outer apply enforces exact parent pins.
c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
def p(t,w,args):
 x,=c.execute('select payload from '+t+' where '+w,args).fetchone()
 return json.loads(x),H(x)
S='3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe'
T='stage643_v181_reconciled_census'
R=('stage643_model_rank','stage643_working_rank')
M='stage643:model:'
N=json.loads(native.read_bytes())
X='tex:de:prefix:together:con'
Q='https://www.informatik.uni-bremen.de/tdki/lehre/ws11/theoinf/TheoInfSkript.pdf#page=54'
refs={
'abtransportieren':('d5b1b3417bb275d8cc6ecbf206b15a2f6a537c436d4c7ebeca5f8d397621e444',153874,'port:de:prefix:across:trans',9253,'verb',[0]),
'Nonkonformist':('ec0a9cf1c76c6b5fb5101bc2c77402e97a0bb063a527411b7c82d2fc12d0eb60',1049302,'form:de:prefix:agreement:con',4420,'noun',[]),
'kontextfrei':('5a872526728de7e4438dd5206a1e4350750aef557417fff49ac35f4bed03745a',110425,X,12002,'adj',[1,2,3]),
'kontextsensitiv':('7ae151418bf9b3c24eb86e681ed0e7c7d1077609673947149c83a273d4168618',110454,X,12002,'adj',[1,2])}
out={}
for w,(cid,line,mi,aid,pos,new) in refs.items():
 m=M+mi; ref=w+'\t'+pos
 z,zh=p(T,'id=?',(cid,)); n=N[str(line)]
 assert z['reference']==ref and z['language']=='de' and z['whole_typed_model'] is None and z['v181_whole_typed_model'] is None and n[1:3]==[w,pos]
 assert len(n[-1])==len(z['slots'])
 for j,x in enumerate(z['slots']):
  assert x['source']==[S,line,j,n[0],None] and x['glosses']==n[-1][j]
  if w=='Nonkonformist' and j==0:assert x['status']=='documented_formation_admission_separate' and x['model']==m
  else:assert x['status']=='undecided' and not x.get('model')
 role={}
 for q in z['all_prior_source_roles']:
  d,dh=p(q['table'],'model=? AND reference=? AND reading=?',(m,ref,q['key']))
  assert dh==q['sha256'] and q['scope_only'] and not d['membership_admitted']
  role[q['key']]=d
  if 'physical_source_reading' in d.get('underlying_source',{}):
   x=d['underlying_source']['physical_source_reading']; j=x['slot']['slot']
   assert (x['physical_line'],x['raw_sha256'],x['source_edition'],x['slot']['glosses'])==(line,n[0],S,n[-1][j])
 mdl,mh=p('model','id=?',(m,)); a,ah=p('membership','id=?',(f'et11:membership:{aid}',))
 assert a['documented_model']==m and c.execute('select model_id from binding where membership_id=?',(a['scope'],)).fetchone()==(m,)
 rank={}
 for r in R:
  pool,ph=p('stage643_current_recorded_pool','rank_table=? AND model=?',(r,m))
  entries=[v for v in pool['recorded_competitors'] if v[1] in (ref,w.lower())]
  assert entries,(w,r)
  rank[r]=dict(pool_SHA=ph,physical_entries=entries)
 assert not c.execute("select id from membership where language='de' and json_extract(payload,'$.word')=?",(w,)).fetchall()
 o=dict(reference=ref,census=cid,census_SHA=zh,source_readings=[z['slots'][j]['source'] for j in new],
    new_full_formation_slots=new,unchanged_slots=sorted(set(range(len(z['slots'])))-set(new)),source_etymology=n[3],model=m,model_SHA=mh,
    anchor={'scope':a['scope'],'word':a['word'],'gloss':a['gloss'],'first':a['documented_first_component'],'SHA':ah},prior_roles=z['all_prior_source_roles'],
    whole_frozen_article_formative_supported=(w=='abtransportieren'),whole_typed_head_all_editions=False,rank_records=rank,canonically_admitted=False)
 if w=='abtransportieren':
  d,=role.values(); b=d['underlying_source']['base_scope']
  assert a['sense']==b['id'] and a['gloss']==b['gloss'] and a['documented_first_component']=='trans-' and 'Partikel ab' in n[3][0]
  o.update(sources=[k['url'] for k in d['underlying_source']['source_pin']],decision='Explicit native ab + transportieren; exact transportieren immediate base; existing trans- retains historical first family formative.')
 if w=='Nonkonformist':
  d,=role.values(); f,=d['underlying_source']['traced_own_physical_triage']['physical_loci']; assert f['raw_sha256']==n[0]
  o.update(already_documented_slots=[0],sources=[k['url'] for k in d['underlying_source']['sources']],hold='Anglican dissent exact slot 1 has a separately indicated English borrowing; not the V69 contemporary social formation; preserve without reassignment.')
 if w=='kontextfrei':
  a0=role['de-specialist:kontextfrei']; assert next(t for t in a0['active_exact_prior_anchors'] if t['scope']==a['scope'])['membership_payload_sha256']==ah
  o.update(sources={'1/2':'https://www2.informatik.uni-hamburg.de/TGI/lehre/vl/SS15/FGI1/Skript/FGI1-Skript_SoSe15.pdf#page=116','3':Q,'base':'https://www.duden.de/rechtschreibung/Kontext'},
   proof={'1':'Hamburg §9.6 explicitly names rule A→w; frozen context-free production slot only.','2':'Hamburg §9.6 explicitly names separate grammar and restricts all production left sides to one nonterminal.','3':'Bremen §6.8 defines a language generated by type-2 grammar, independently of rule or grammar scope.'},
   hold='Ordinary without context slot 0 not transferred. Formation evidence preserves ambiguity of German compound vs loan translation; not exclusive history.')
 if w=='kontextsensitiv':
  dd=role['de-specialist:kontextsensitiv']
  assert [h['slot'] for h in dd['verified_frozen_scope_slots']]==new
  for f in dd['verified_frozen_scope_slots']: assert (f['source_line'],f['raw_sha256'],f['gloss'])==(line,n[0],n[-1][f['slot']])
  assert 'kontextfreien Grammatik' in n[-1][3][0]
  o.update(sources={'base':'https://www.duden.de/rechtschreibung/Kontext','0':'https://www.duden.de/rechtschreibung/kontextsensitiv','1/2':'https://www.informatik.uni-bremen.de/tdki/lehre/ws11/theoinf/TheoInfSkript.pdf#page=53','3':Q},
   bounded_only={'0':'ordinary linguistic subreading: occurrence of a linguistic unit depends on context; not blanket mental, social or pragmatic use', '3':'Normalized candidate language generated by a context-sensitive grammar (type 1), separate from context-free class. Raw frozen original gloss is incorrect and unchanged. Candidate not counted and not applied.'},
   decision='V31 exact formal rewrite-rule and grammar slots only, independently supported by formal grammar source. Both possible immediate origin routes retain Kontext/context < contextus; never migrate to SENT.')
 out[w]=o
print(json.dumps(dict(schema='interal-d285-de-six-exact-native-formation-scopes/1',db_SHA=D,native_receipt_SHA=sha(native),native_archive_SHA=S,documentary_routes_total=sum(len(o['new_full_formation_slots']) for o in out.values()),cases=out,shared_db_writes=0,admission_changes=0,frequency_changes=0),ensure_ascii=False,sort_keys=True,indent=2))
