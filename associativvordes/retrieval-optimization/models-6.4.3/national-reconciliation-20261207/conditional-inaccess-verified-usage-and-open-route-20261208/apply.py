"""Record exact noun witnesses without claiming a forced derivational route."""
import argparse,gzip,hashlib,itertools,json,shutil,sqlite3
from pathlib import Path
BASE='f523e2cf97760e5485675702920da50e8c4bafb87095792f56aee4e6cee1cb67'
QUEUE='c825d391c6991ff40b4d990347cf26aa349867857b982dbdf0008bff548e2886'
T='stage643_conditional_exact_inaccess_routes_20261208'
def J(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def H(x):return hashlib.sha256(J(x).encode()).hexdigest()
def sha(p):
 with open(p,'rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def req(ok,s):
 if not ok:raise ValueError(s)
def ro(p):return Path(p).resolve().as_uri()+'?immutable=1'
def exact(d):
 a=d['evidence']
 return d['reference']=='inaccess\tnoun' and d['slot_gloss']==['Lack of access.'] and a['noun_identity_is_confirmed'] and len(a['exact_noun_sources'])==2 and len(a['unresolved_competing_routes'])==2
def build(base,queue,inputs):
 req((sha(base),sha(queue))==(BASE,QUEUE),'not the exact preceding conditional baseline')
 q=list(map(json.loads,gzip.open(queue,'rt')));req(len(q)==16,'queue extent drift')
 d=json.loads(inputs.read_text());[x]=[a for a in q if a['reference']=='inaccess\tnoun'];s=x['slot'];src=x['source'];fam=x['family']
 req(exact(d) and (d['census_key'],d['family'],d['source'],d['slot_gloss'])==(x['census_key'],fam,src,s['glosses']),'changed exact source')
 req(x['source_kind']=='primary' and s['status']=='undecided' and not s['holds'] and not s['proofs'],'changed protections')
 roles={}
 with sqlite3.connect(ro(base),uri=True)as c:
  routes=d['evidence']['unresolved_competing_routes']
  for name,id in routes.items():
   rank=[]
   for rt in ('stage643_model_rank','stage643_working_rank'):
    p=json.loads(c.execute('select payload from stage643_current_recorded_pool where rank_table=? and model=?',(rt,id)).fetchone()[0]); req((p['family'],p['language'])==(fam,'en'),'rank scope mismatch')
    rec=[v for v in p['recorded_competitors'] if v[:2]==['external',x['reference']]]
    rank.append(dict(current_bound_record=rec,documented_representative=p.get('documented_representative'),F_lower=p.get('representative_F_lower')))
   req(rank[0]==rank[1],'rank mirrors differ')
   roles[name]=rank[0]|dict(model=id)
 a=roles['back_formation_from_the_existing_adjectival_branch'];b=roles['direct_prefixation_to_existing_noun']
 [old]=a['current_bound_record'];assert old[3] < a['F_lower'] and not b['current_bound_record'] and b['F_lower'] < old[3]
 k=H(['en',fam,x['reference'],src])
 return {k:d|dict(kind='verified_noun_usage_with_unresolved_derivational_direction',status='remain_open',counterfactual_ranking=roles,known_upper_below_existing_adjectival_incumbent=True,does_not_establish_direct_noun_route_dominance=True,rank_changed=False,membership_admitted=False,frequency_changed=False)},q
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
