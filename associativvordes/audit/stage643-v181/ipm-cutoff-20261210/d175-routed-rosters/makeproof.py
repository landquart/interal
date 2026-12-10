import sqlite3,json,hashlib
c=sqlite3.connect('file:V181.sqlite?mode=ro',uri=True)
R=('stage643_model_rank','stage643_working_rank')
H=lambda x:hashlib.sha256(x.encode()).hexdigest()
bases=[
 ('jac:de:prefix:direction:in','jac:de:latin-pivot:iniectio',127,5594,5595),
 ('jac:de:prefix:under:sub','jac:de:latin-pivot:subiectivus',143,5602,5600),
 ('trah:de:prefix:out:ex','trah:de:latin-pivot:extractio',128,12160,12165),
 ('tribu:en:prefix:back:re','tribu:en:latin-pivot:retributio',128,12238,12237),
]
P='stage643:model:'
rows=[]
for old,new,v,scope,win in bases:
 old=P+old;new=P+new
 owner,=c.execute('select payload from stage643_owner_postroot_batch_model_split_history where legacy_model=? and revision=?',(old,v)).fetchone()
 archive={t:c.execute('select payload from stage643_original_cap_model_disposition where model=? and rank_table=?',(old,t)).fetchone()[0] for t in R}
 before=json.loads(archive[R[0]])['recorded_competitors']
 assert json.loads(archive[R[1]])['recorded_competitors']==before
 exact=[]
 for item in before:
  found=[]
  for t,col in [('stage643_v41_exact_shared_primary_pivot_scopes','reading'),('stage643_v33_exact_national_native_scoped_population','reading'),('stage643_v21_indexed_national_morphology','reading'),('stage643_national_competitor_evidence','sense')]:
   for k,x in c.execute(f'select {col},payload from {t} where model=? and reference=?',(old,item[1])):
    found.append(dict(table=t,key_field=col,key=k,sha256=H(x),record=item))
  if item[1].startswith('intersubjektiv'):
   assert not found
   key='6acc40dd12a195564d9f99758e0134b1f724344f3394fdba4683f040e6816363'
   x,=c.execute('select payload from stage643_v154_national_competitor_census where census_key=?',(key,)).fetchone()
   found.append(dict(table='stage643_v154_national_competitor_census',key_field='census_key',key=key,
       sha256=H(x),record=item,independent_source='https://ids-pub.bsz-bw.de/frontdoor/deliver/index/docId/6538/file/SDS_19_2000.pdf#page=172'))
  assert len(found)==1,found
  exact+=found
 p=dict(legacy=old,child=new,revision=v,owner_sha256=H(owner),
        anchor=f'et11:membership:{scope}',anchor_sense=f'et11:sense:{scope}',winner=f'et11:lexeme:{win}',
        historical_hash={t:H(x) for t,x in archive.items()},exact_sources=exact)
 rows.append(p)
print(json.dumps(rows,ensure_ascii=False,indent=2,sort_keys=True))
