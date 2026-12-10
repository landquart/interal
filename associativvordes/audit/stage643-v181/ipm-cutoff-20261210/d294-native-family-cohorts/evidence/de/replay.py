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
SCH='scrib:de:german-pivot:schrift'; UN='scrib:de:native-prefix:unter'; REG='reg:de:latin-pivot:regio'; RE='reg:de:latin-pivot:rector'
U='s642:membership:bf4deadaeca9b93f5963d7350ec821a5eda8eae42e6ed826322a7b0bb579cfab'
refs={
'Druckschrift':(123829,SCH,'et11:membership:498',[1],'DWB itself defines declaration as printed book opposed to Handschrift; Adelung explicitly analyses printed Schrift and GWB separates printed work/small publication from typeface. Written-object print sense distinct from already documented typeface.', ['https://lautwandel.de/lemma/druckschrift/dwb','https://lautwandel.de/lemma/druckschrift/adelung','https://lautwandel.de/lemma/druckschrift/gwb']),
'Unterschrift':(9570,UN,U,[0],'Grimm DWB vol24 col1803 declares derivation from unterschreiben; exact individual signature in documents was patterned after Latin subscriptio (calque, not direct loan). The accepted native sign-document verb locus is distinct from merely writing below or metaphorically agreeing.', ['https://lautwandel.de/lemma/unterschrift/dwb','https://www.duden.de/rechtschreibung/Unterschrift']),
'Rektorat':(270266,RE,'et11:membership:9959',[0],'Direct Medieval Latin rectoratus, independently supported for office/tenure, retains earlier rector. Modern compound meaning premises and institutional collective do not inherit decision; admitted Rektor school leader is a carrier anchor, not identical office.', ['https://www.duden.de/rechtschreibung/Rektorat','https://www.duden.de/rechtschreibung/Rektor']),
'Regiolekt':(132778,REG,'et11:membership:12927',[0],'Duden explicitly identifies Region and analogy to Dialekt, converging with frozen Regio- + Lekt. Clipping of German noun removes n outside reconstructed reg root and leaves the full historical regio carrier. Exact regional language variety only.',['https://www.duden.de/rechtschreibung/Regiolekt','https://www.duden.de/rechtschreibung/Region']),
'Abschrift':(94377,SCH,'et11:membership:498',[],'Older MHG abeschrift establishes continuity. Current action definition references Abschreiben but does not choose historical ab- verbal formation vs older Schrift compound.', ['https://lautwandel.de/lemma/abschrift/dwb']),
'Mitschrift':(502260,SCH,'et11:membership:498',[],'Definitions establish act of taking notes vs notes as result, not historical primary route. No exact registered mit- model; do not infer Schrift branch from ending.', ['https://www.duden.de/rechtschreibung/mitschreiben']),
'Niederschrift':(405853,SCH,'et11:membership:498',[],'Frozen article explicitly derives from niederschreiben via implicit nominalization, both act and result. No registered nieder- carrier; resist collapsing it into inherited Schrift merely by ending.', ['https://lautwandel.de/lemma/niederschreiben/dwb']),
'überregional':(247254,REG,'et11:membership:12928',[],'Semantic derivation plausible, but native article has no formation statement and comparison Duden definition alone does not provide authoritative production chronology. Keep existing recorded status without new typed formation.', ['https://www.duden.de/rechtschreibung/ueberregional'])}
N=json.loads(native.read_bytes())
def anchor(scope,model):
 a,ah=p('membership','id=?',(scope,))
 assert a['documented_model']==model and c.execute('select model_id from binding where membership_id=?',(scope,)).fetchone()==(model,)
 return a,{'scope':scope,'sense':a['sense'],'name':a['word'],'gloss':a['gloss'],'first':a['documented_first_component'],'SHA':ah}
out={}
for w,(line,mi,aid,new,why,links) in refs.items():
 m=M+mi; n=N[str(line)]; ref=w+'\t'+n[2]
 ids=c.execute("select id from "+T+" where json_extract(payload,'$.reference')=?",(ref,)).fetchall();assert len(ids)==1
 cid=ids[0][0];z,zh=p(T,'id=?',(cid,));assert z['language']=='de' and z['reference']==ref and z['whole_typed_model'] is None and not z['supplementary_slots'] and n[1]==w
 assert len(n[-1])==len(z['slots'])
 for j,x in enumerate(z['slots']):
  assert x['source']==[S,line,j,n[0],None] and x['glosses']==n[-1][j]
  if w=='Druckschrift' and j==0:assert x['status']=='documented_formation_admission_separate' and x['model']==m
  else:assert x['status']=='undecided' and not x.get('model') and not x['holds']
 for q in z['all_prior_source_roles']:
  d,dh=p(q['table'],'model=? AND reference=? AND reading=?',(m,ref,q['key']))
  assert dh==q['sha256'] and q['scope_only'] and not d['membership_admitted']
 mdl,mh=p('model','id=?',(m,));a0,a=anchor(aid,m)
 rank={}
 for r in R:
  pool,ph=p('stage643_current_recorded_pool','rank_table=? AND model=?',(r,m))
  entries=[v for v in pool['recorded_competitors'] if v[1] in (ref,w.lower())]
  rank[r]=dict(pool_SHA=ph,physical_entries=entries)
 assert not c.execute("select id from membership where language='de' and json_extract(payload,'$.word')=?",(w,)).fetchall()
 o=dict(reference=ref,census=cid,census_SHA=zh,source_readings=[z['slots'][j]['source'] for j in new],all_source_glosses=n[-1],native_statement=n[3],
    new_full_formation_slots=new,unchanged_slots=sorted(set(range(len(z['slots'])))-set(new)),decision=why,proposed_model=m if new else None,
    compared_model_SHA=mh,existing_model_anchor=a,source_links=links,prior_roles=z['all_prior_source_roles'],
    whole_frozen_article_formative_supported=len(new)==len(z['slots']),whole_typed_head_all_editions=False,canonically_admitted=False,rank_records_preserved=rank)
 if w=='Niederschrift': assert 'vom Verb niederschreiben' in n[3][0]
 if w in ('Niederschrift','Mitschrift','Abschrift'):
  stem={'Niederschrift':'nieder','Mitschrift':'mit','Abschrift':'ab'}[w]
  assert not c.execute("select id from model where language='de' and family='et11:family:scrib' and id like ?",('%:'+stem,)).fetchall()
 if w=='Druckschrift':
  assert 'printed-publication' in d['underlying_source']['source_role_summary'];o['already_documented_slots']=[0]
 if w=='Unterschrift':
  rr=a0['source']['published_binding'];assert rr['source_locus'][2:][0]==70898 and rr['source_locus'][-1]==0 and 'eigenen Namens' in rr['exact_source_reading'];o['exact_donor_locus']=rr['source_locus']
 if w=='Rektorat':
  h,=d['frozen_proofs']; assert [h['source_sha256'],h['line'],h['slot'],h['raw_sha256'],None]==z['slots'][0]['source']
 if w=='Regiolekt':assert n[3]==['Determinativkompositum aus Regio- und Lekt']
 out[w]=o
print(json.dumps(dict(schema='interal-d293-de-four-native-formation-and-four-holds/1',db_SHA=D,native_receipt_SHA=sha(native),native_archive_SHA=S,documentary_routes_total=sum(len(o['new_full_formation_slots']) for o in out.values()),cases=out,shared_db_writes=0,admission_changes=0,frequency_changes=0),ensure_ascii=False,sort_keys=True,indent=2))
