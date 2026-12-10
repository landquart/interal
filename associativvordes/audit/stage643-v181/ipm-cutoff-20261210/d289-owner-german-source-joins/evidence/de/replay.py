import sqlite3,json,hashlib,sys
from pathlib import Path
src,native=map(Path,sys.argv[1:])
def H(x):return hashlib.sha256(x.encode()).hexdigest()
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
D='a28aa9249b7db1ad35ec564e8dda7473fec4c5f6167f73d44fe74371f8f30d5e'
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
DA='da:de:latin-pivot:data'
COMP='pon:de:latin-pivot:componens'
COMM='pon:de:latin-pivot:compositio'
refs={
'Hauptkomponente':('8d3b09584bc265a8f69a9368ecdd222cdc3dded23d7ae28d6c7e8acea88ee368',1343939,COMP,9153,[0]),
'Datenautobahn':('c3b40bff75b5a9eacdced83d96ac2526a5334f7ec199bcc84bda6f8e9ef80f44',381486,DA,3412,[0]),
'Datensicherung':('f39d581c670a894b9c963f93cdfa39d3d1cbdbbdd696acea4278e5fc28ff389e',58912,DA,3412,[0]),
'Halbvokal':('37c459bb693ac7851b1ee860a8cc2ac165a19dd1427d91f159791fe4b773c12f',70768,'voc:de:latin-pivot:uocalis',12683,[0]),
'Druckschrift':('f80fef55d4e6102e4aa319525ea491c97c239117c648dd610bd18e98ed770e38',123829,'scrib:de:german-pivot:schrift',498,[])}
def anchor(i,m):
 d,h=p('membership','id=?',(f'et11:membership:{i}',))
 assert d['documented_model']==m and c.execute('select model_id from binding where membership_id=?',(d['scope'],)).fetchone()==(m,)
 return dict(scope=d['scope'],name=d['word'],gloss=d['gloss'],first=d['documented_first_component'],SHA=h)
out={}
for w,(cid,line,mi,aid,new) in refs.items():
 m=M+mi; ref=w+'\tnoun'; z,zh=p(T,'id=?',(cid,)); n=N[str(line)]
 assert z['reference']==ref and z['language']=='de' and z['whole_typed_model'] is None and not z['supplementary_slots'] and n[1:3]==[w,'noun']
 assert len(n[-1])==len(z['slots'])
 for j,x in enumerate(z['slots']):
  assert x['source']==[S,line,j,n[0],None] and x['glosses']==n[-1][j]
  if w=='Druckschrift' and j==0:assert x['status']=='documented_formation_admission_separate' and x['model']==m
  else:assert x['status']=='undecided' and not x.get('model')
 for q in z['all_prior_source_roles']:
  d,dh=p(q['table'],'model=? AND reference=? AND reading=?',(m,ref,q['key']))
  assert dh==q['sha256'] and q['scope_only'] and not d['membership_admitted']
 mdl,mh=p('model','id=?',(m,)); a=anchor(aid,m)
 rank={}
 for r in R:
  pool,ph=p('stage643_current_recorded_pool','rank_table=? AND model=?',(r,m))
  entries=[v for v in pool['recorded_competitors'] if v[1] in (ref,w.lower())]
  assert entries,(w,r)
  rank[r]=dict(pool_SHA=ph,physical_entries=entries)
 assert not c.execute("select id from membership where language='de' and json_extract(payload,'$.word')=?",(w,)).fetchall()
 o=dict(reference=ref,census=cid,census_SHA=zh,source_readings=[z['slots'][j]['source'] for j in new],
    new_full_formation_slots=new,unchanged_slots=sorted(set(range(len(z['slots'])))-set(new)),source_etymology=n[3],model=m,model_SHA=mh,
    anchor=a,prior_roles=z['all_prior_source_roles'],whole_typed_head_all_editions=False,rank_records=rank,canonically_admitted=False)
 if w=='Hauptkomponente':
  assert n[-1]==[['größte, wichtigste Komponente']] and a['name']=='Komponente'
  owner={}
  for k,key in ((a['scope'],m),('et11:membership:9155',M+COMM)):
   d0,h=p('stage643_owner_postroot_batch_scope_route','scope=? AND child_model=?',(k,key))
   assert d0['exact_owner_row']['new_model']==key
   owner[key]={'scope':k,'branch':d0['exact_owner_row']['branch'],'owner_row_SHA':h}
  assert owner[m]['branch']=='participle:-nt / latin-pivot:componens' and owner[M+COMM]['branch']=='action:-tion / latin-pivot:compositio'
  for r in R:
   for wrong in ('pon:de:prefix:together:con',COMM):
    ww,_=p('stage643_current_recorded_pool','rank_table=? AND model=?',(r,M+wrong))
    assert not [v for v in ww['recorded_competitors'] if v[1] in (ref,w.lower())]
  o.update(sources=['https://www.duden.de/rechtschreibung/Komponente','https://reposit.haw-hamburg.de/bitstream/20.500.12738/8002/1/IKM_Thesis_Mario_Wegner.pdf#page=35'],exact_owner_contrast=owner,
   user_scoped_model_decision='Hauptkomponente и Komponente это одна модель',decision='Native Haupt + Komponente; D285 successor owner split and HAW paired same-object usage corroborate. No transfer to Komposition.')
 if w in ('Datenautobahn','Datensicherung'):
  digital=[anchor(i,m) for i in (3419,3420)]
  assert [d['name'] for d in digital]==['Datenbank','Metadaten']
  o.update(accepted_digital_route_precedents=digital,direct_lexical_carrier='Daten in the digital sense; not a claim that the separate measurement sense of admitted Daten 3412 is identical.',
   sources=['https://www.duden.de/rechtschreibung/Daten'])
  if w=='Datenautobahn':
   o['sources']+=['https://www.duden.de/rechtschreibung/Datenautobahn']
   o['decision']='Duden documents formation following information highway, with native German Daten retained as carrier. Not exclusively claimed as internally coined.'
  else:
   assert 'Vorgang' in n[-1][0][0] and 'das Ergebnis' in n[-1][1][0]
   o['sources']+=['https://www.bsi.bund.de/SharedDocs/Downloads/DE/BSI/Grundschutz/Umsetzungshinweise/Umsetzungshinweise_2021/Umsetzungshinweis_zum_Baustein_CON_3_Datensicherungskonzept.pdf?__blob=publicationFile&v=1#page=12','https://www.duden.de/rechtschreibung/Sicherungskopie']
   o['decision']='BSI exact technical backup process via copies, Daten + Sicherung; not Datensicherheit and not exact evidence for archived medium/copy metonymy [1].'
 if w=='Halbvokal':
  assert d['frozen_readings'][0]['raw_sha256']==n[0] and 'aus halb und Vokal' in n[3][0]
  o.update(sources=d['shared_base_sources']+['https://www.duden.de/rechtschreibung/Halbvokal'],decision='Explicit halb + phonetic Vokal from vocalis; admitted musical adjective vokal maps first formative, is not same-sense semantic parent.')
 if w=='Druckschrift':
  o.update(already_documented_slots=[0],hold='Printed-document slot [1] not an exact same meaning of the prior script-shape source; untouched.')
 out[w]=o
print(json.dumps(dict(schema='interal-d287-de-four-exact-native-formation-scopes/1',db_SHA=D,native_receipt_SHA=sha(native),native_archive_SHA=S,documentary_routes_total=sum(len(o['new_full_formation_slots']) for o in out.values()),cases=out,shared_db_writes=0,admission_changes=0,frequency_changes=0),ensure_ascii=False,sort_keys=True,indent=2))
