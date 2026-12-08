"""Record exact historical deliverer rescue formation without altering generic agent or counts."""
import argparse,gzip,hashlib,itertools,json,shutil,sqlite3
from pathlib import Path
BASE='b2affa8731f017876cc209a5321ff2a06af5e97d5f98e46ffc588a2fa7ec8cd5'
QUEUE='c7822fdf293c197d8e3f4c3b2b0841ddd192815bb470c512c7a8f9e431d3cba3'
T='stage643_conditional_exact_rescue_deliverer_20261208'
def J(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def H(x):return hashlib.sha256(J(x).encode()).hexdigest()
def sha(p):
 with open(p,'rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def req(ok,s):
 if not ok:raise ValueError(s)
def ro(p):return Path(p).resolve().as_uri()+'?immutable=1'
KEY='3558167f528de5f6104ff6507863d1205d3ac0ee5ed24248d9044188043be612'
MODEL='stage643:model:liber:en:prefix:away:de'
MEM='et11:membership:6008'
REF='deliverer\tnoun'
G='stage643_conditional_exact_agent_deliverer_20261208'
def exact(d):
 a=d['sources']
 return (d['reference']==REF and d['family']=='et11:family:liber' and
         a['ned']['scope']=='rescue' and a['ned']['printed_page']==168 and
         a['ned']['explicit_route']=='Old French nominal borrowing' and
         a['anglo_norman']['head']=='deliverour' and a['anglo_norman']['exact_variant']=='delivrere' and
         a['anglo_norman']['scope']=='rescue' and
         a['historical_first_formative']=='de-' and a['generic_slot_unchanged'] is True and a['generic_slot_proof_preserved_but_certainty_reopened'] is True)
def build(base,queue,inputs):
 req((sha(base),sha(queue))==(BASE,QUEUE),'not the exact preceding conditional baseline')
 q=list(map(json.loads,gzip.open(queue,'rt')));req(len(q)==12,'queue extent drift')
 D=json.loads(inputs.read_text());hit={};remaining=[]
 req(set(D)=={KEY},'unexpected scope')
 with sqlite3.connect(ro(base),uri=True)as c:
  for x in q:
   k=x['census_key'];d=D.get(k)
   if not d:remaining.append(x);continue
   fam=x['family'];s=x['slot'];src=x['source']
   req(exact(d) and (d['source'],d['family'],d['reference'],d['source_slot_sha256'],d['source_gloss'])==(src,fam,x['reference'],H(s),s['glosses']),'changed scope or evidence')
   req(x['source_kind']=='primary' and s['status']=='undecided' and not s['holds'] and not s['proofs'] and not x['prior_roles'],'changed protections or prior decision')
   (raw,)=c.execute('select payload from '+G).fetchone();g=json.loads(raw)
   req(hashlib.sha256(raw.encode()).hexdigest()==d['generic_agent_payload_sha256'],'generic agent proof drift')
   req(g['formation_model_key']=='liber:en:native-suffix:agent:-er' and g['other_source']==src and g['source'][2]==0 and src[2]==1,'source conflation')
   exact_generic=d['restored_generic']
   req(exact_generic['source']==g['source']==exact_generic['slot']['source'] and exact_generic['slot']['glosses']==g['scope_gloss'] and exact_generic['census_key']==k and exact_generic['reference']==REF and exact_generic['family']==fam,'restored prior generic scope drift')
   req(exact_generic['source_kind']=='primary' and exact_generic['language']=='en' and not exact_generic['prior_roles'] and exact_generic['slot']['status']=='undecided' and not exact_generic['slot']['proofs'] and not exact_generic['slot']['holds'],'original generic scope protection drift')
   req(not any(row['source']==g['source'] for row in q),'duplicate generic scope')
   (p0,)=c.execute('select payload from stage643_v163_reconciled_census where id=?',(k,)).fetchone()
   z=json.loads(p0)
   req(len(z['slots'])==2 and all(z['slots'].count(row['slot'])==1 for row in [x,exact_generic]),'earlier census changed')
   req(d['sources']['ned']['transfer_scope_same_head'] is True,'no specific conflation counterevidence')
   m,b=c.execute('select m.payload,b.model_id from membership m join binding b on m.id=b.membership_id where m.id=?',(MEM,)).fetchone()
   u=json.loads(m);req((hashlib.sha256(m.encode()).hexdigest(),u['family'],u['word'],u['documented_first_component'],b)==(d['membership_payload_sha256'],fam,'deliver','de-',MODEL),'existing stem/first-formative drift')
   req(g['shared_recorded_model']==b,'historical comparator drift')
   rank={}
   for t in ('stage643_model_rank','stage643_working_rank'):
    row=c.execute('select payload from stage643_current_recorded_pool where rank_table=? and model=?',(t,b)).fetchone()
    req(row is not None,'ranking model not recorded')
    p=json.loads(row[0]);ll=[v for v in p['recorded_competitors'] if v[:2]==['external',REF]]
    req(len(ll)==1 and p['documented_representative']=='et11:lexeme:6008' and ll[0][3]<p['representative_F_lower'],'historical counterfactual bound drift')
    rank[t]=dict(current_bound_record=ll[0],documented_representative=p['documented_representative'],F_lower=p['representative_F_lower'])
   req(rank['stage643_model_rank']==rank['stage643_working_rank'],'rank mirror conflict')
   k2=H(['en',fam,REF,src])
   hit[k2]=dict(d,census_key=k,documentary_model=MODEL,kind='documented_earlier_rescue_nominal_borrowing',status='documented_historical_formation_no_global_rank_claim',preserved_rank=rank,original_meaning_scope_distinct=True,frequency_changed=False,membership_admitted=False,rank_changed=False)
   k3=H(['en',fam,REF,exact_generic['source']])
   hit[k3]=dict(census_key=k,reference=REF,source=exact_generic['source'],source_slot_sha256=H(exact_generic['slot']),kind='reopened_exact_generic_formation_due_to_older_transfer_under_loan_head',status='historical_route_open',candidate_paths=[g['formation_model_key'],MODEL],previous_generic_proof_preserved=True,membership_admitted=False,frequency_changed=False,rank_changed=False)
   remaining.append(exact_generic)
 req(len(hit)==2 and len(D)==1 and len(remaining)==12,'wrong conditional coverage')
 remaining.sort(key=lambda x:(x['census_key'],x['source'][2]))

 return dict(sorted(hit.items())),remaining
def audit(base,out,data):
 with sqlite3.connect(ro(out),uri=True)as c:
  c.execute('attach ? as anchor',(ro(base),))
  def sc(db):return dict(c.execute(f"select name,sql from {db}.sqlite_schema where name not like 'sqlite_%'"))
  old,new=sc('anchor'),sc('main');req(set(new)-set(old)=={T} and all(new[k]==v for k,v in old.items()),'schema drift')
  n=0
  for t, in c.execute("select name from anchor.sqlite_schema where type='table' and name not like 'sqlite_%'"):
   n+=1;cols=c.execute(f'pragma anchor.table_info("{t}")').fetchall();order=','.join(str(i+1) for i in range(len(cols)))
   sql='select * from {}."'+t+'" order by '+order
   req(all(a==b for a,b in itertools.zip_longest(c.execute(sql.format('anchor')),c.execute(sql.format('main')))),'original table changed: '+t)
  req(dict(c.execute('select * from '+T))=={k:J(v) for k,v in data.items()},'wrong scope output')
  req(c.execute('pragma quick_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
  return n
def main():
 p=argparse.ArgumentParser()
 for a in ('base','queue','input'):p.add_argument('--'+a,type=Path,required=True)
 for a in ('out','audit','remainder'):p.add_argument('--'+a,type=Path)
 a=p.parse_args();h,q=build(a.base,a.queue,a.input)
 if a.out:
  tmp=a.out.with_suffix('.tmp');req(not a.out.exists() and not tmp.exists(),'stale destination')
  shutil.copyfile(a.base,tmp)
  try:
   with sqlite3.connect(tmp)as c:
    c.execute('create table '+T+'(id text primary key,payload text not null) without rowid')
    c.executemany('insert into '+T+' values(?,?)',[(k,J(v))for k,v in h.items()])
   tmp.replace(a.out)
  finally:tmp.unlink(missing_ok=True)
 if a.remainder:a.remainder.write_bytes(gzip.compress(''.join(J(x)+'\n'for x in q).encode(),9,mtime=0))
 print(J(dict(scope_count=len(h),proofs=h,remaining=len(q),original_tables_validated=audit(a.base,a.audit,h) if a.audit else None,target_sha256=sha(a.out or a.audit) if a.out or a.audit else None)))
if __name__=='__main__':main()
