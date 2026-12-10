import sqlite3,json,hashlib,sys
from pathlib import Path
src,native=map(Path,sys.argv[1:])
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def H(p):return hashlib.sha256(p.encode()).hexdigest()
D='4ec3a7dcf8f99ffc2a9ee29aab5bee7781233109460070b2f041411d29990cc8'  # logically pinned by the parent compiler
c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
def p(t,w,args):
 x,=c.execute('select payload from '+t+' where '+w,args).fetchone()
 return json.loads(x),H(x)
S='3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe'
T='stage643_v181_reconciled_census';M='stage643:model:'
duden='https://www.duden.de/rechtschreibung/'
raw=json.loads(native.read_bytes()); assert raw['source_SHA']==S
R=('stage643_model_rank','stage643_working_rank')
refs=[
 ('modern','adj',30753,1,'mod:de:latin-pivot:modernus',7642,True,'Exact adjective fashionable/current style; Brockhaus lists that exact reading under direct French moderne < Latin modernus, not derived from German Mode. Duden printed meaning confirms fashion-context use. V22 source only modern contemporary [0], already overlaid; epoch-specific [2] untouched.', ['https://brockhaus.de/ecs/julex/article/modern','https://www.duden.de/rechtschreibung/modern_neu_modisch','https://download.fimsschools.com/german/Der%20Duden%20Band%2010.%20Das%20Bedeutungsw%C3%B6rterbuch.pdf#page=439']),
 ('Präventivschlag','noun',99620,0,'ven:de:french-pivot:preventif',1028,True,'V82 independently proves exact first compound constituent präventiv and its preventive sense. Owner moved the exact same base to preventif for post-root -iv and transferred several exact compounds built on it. Documentary only for this native slot, not authority to transfer a recorded comparison or alter precedent.', ['https://www.duden.de/rechtschreibung/Praeventivschlag','https://www.duden.de/rechtschreibung/praeventiv','https://www.cnrtl.fr/definition/pr%C3%A9ventifs']),
 ('merkantilistisch','adj',25959,0,'merc:de:romance-pivot:mercantile',7076,True,'Exact economic policy adjective. Duden directly defines adjective with Merkantilismus; owner moved precisely that donor to the existing mercantile branch with -ant- from German merkantil and the Romance carrier. Preserve V41 old Latin-mercor evidence and identity without broader historic or rank reassignment.', ['https://www.duden.de/rechtschreibung/merkantilistisch','https://www.duden.de/rechtschreibung/Merkantilismus','https://www.duden.de/rechtschreibung/merkantil'])
]

ls=[t for t, in c.execute("select name from sqlite_master where type='table' and name like '%formation_scope_overlay' order by name")]
out={};held={}
for w,pos,line,j,mid,aid,ready,why,links in refs:
 ref=w+'\t'+pos;m=M+mid;a=raw['articles'][str(line)]
 assert a['word']==w and a['pos']==pos
 z0,=[t for t in a['targets'] if t['reference']==ref and t['census_source_slot']==j]; ci=z0['census']
 z,zh=p(T,'id=?',(ci,));s=z['slots'][j]
 assert z['reference']==ref and z['language']=='de' and z['whole_typed_model'] is None
 assert s['source']==z0['source_key']==[S,line,j,a['source_sha256'],None] and s['glosses']==z0['raw_glosses'] and s['status']=='undecided' and not s['holds']
 assert not any(c.execute('select 1 from '+t+' where census_id=? and source_slot=?',(ci,j)).fetchone() for t in ls)
 assert not c.execute("select 1 from membership where language='de' and json_extract(payload,'$.word')=?",(w,)).fetchall()
 mdl,mh=p('model','id=?',(m,)); ak=f'et11:membership:{aid}';a0,ah=p('membership','id=?',(ak,))
 assert a0['documented_model']==m and c.execute('select model_id from binding where membership_id=?',(ak,)).fetchone()==(m,)
 prior=[]
 for q in z['all_prior_source_roles']:
  qq,qh=p(q['table'],'model=? AND reference=? AND reading=?',(q['model'],ref,q['key']))
  assert qh==q['sha256'] and q['scope_only'] and ('hold' not in q['classification'] or (w=='intervallisch' and q['table']=='stage643_v33_exact_national_native_scoped_population'))
  prior.append(dict(role=q,payload=qq))
 mm={m}|{q['model'] for q in z['all_prior_source_roles']}
 ranks={}
 for model in sorted(mm):
  ranks[model]={}
  for r in R:
   if not c.execute("select 1 from stage643_current_recorded_pool where rank_table=? AND model=?",(r,model)).fetchone():
    ranks[model][r]={"SHA":None,"exact_held_entries":[],"absent_projection":True};continue
   Pool,ph=p('stage643_current_recorded_pool','rank_table=? AND model=?',(r,model))
   ranks[model][r]={'SHA':ph,'exact_held_entries':[v for v in Pool['recorded_competitors'] if v[1] in (ref,ref.replace('\t',r'\t'),w.lower())]}
 owner=[]
 if w=='modern':
  assert any(c.execute('select 1 from '+t+' where census_id=? and source_slot=0',(ci,)).fetchone() for t in ls)
  assert len(prior)==1 and prior[0]['payload']['frozen_readings'][0]['slot']==0
 else:
  assert len(prior)==1
  old=prior[0]['role']['model'];assert old!=m
  for x, in c.execute('select payload from stage643_owner_postroot_batch_model_split_history where legacy_model=? order by revision',(old,)):
   evt=json.loads(x)
   assert evt['authority']=='user_direct_correction'
   if ak in evt['exact_owner_rows'] and evt['exact_owner_rows'][ak]['new_model']==m:
    owner.append(dict(SHA=H(x),revision=evt['revision'],case=evt['exact_owner_rows'][ak]))
  assert len(owner)==1
  assert not c.execute('select 1 from model where id=?',(old,)).fetchall()
  if w=='Präventivschlag':
   assert prior[0]['payload']['underlying_source']['base_scope']['id']==a0['sense']
  else:
   assert prior[0]['payload']['independent_evidence_scope']=='exact_head_pos_original_published_quotation'

 rr=dict(reference=ref,census=ci,census_SHA=zh,source_readings=[s['source']],source_glosses=[s['glosses']],source_compounding=a['etymology'],new_full_formation_slots=[j] if ready else [],unmodified_slots=sorted(set(range(len(z['slots'])))-({j} if ready else set())),decision=why,proposed_model=m if ready or w=='Datensicherung' else None,model_SHA=mh if ready or w=='Datensicherung' else None,anchor_contrast_model=m if w=='Teleobjektiv' else None,existing_model_anchor={'scope':ak,'sense':a0['sense'],'name':a0['word'],'gloss':a0['gloss'],'first':a0['documented_first_component'],'SHA':ah},source_links=links,prior_roles=z['all_prior_source_roles'],prior_payloads=prior,prior_overlay_match_count=0,donor_owner_event=owner,rank_records_preserved=ranks,whole_frozen_article_formative_supported=ready and len(z['slots'])==1,whole_typed_head_all_editions=False,canonically_admitted=False)
 (out if ready else held)[w]=rr
print(json.dumps(dict(schema='interal-d302-de-modernus-preventif-mercantile/1',parent_logical_SHA=D,native_receipt_SHA=sha(native),native_archive_SHA=S,documentary_routes_total=len(out),cases=out,comparison_drafts=held,shared_db_writes=0,admission_changes=0,frequency_changes=0),ensure_ascii=False,sort_keys=True,indent=2))
