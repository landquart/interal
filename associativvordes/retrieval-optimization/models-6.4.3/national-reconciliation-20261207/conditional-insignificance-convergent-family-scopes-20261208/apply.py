"""Validate distinct English family placements without changing ranks or membership."""
import argparse,gzip,hashlib,itertools,json,shutil,sqlite3
from pathlib import Path
BASE='5e948921bcce12723e3afbe0e643d5294ca719f3157147acd74f7aed37ce9f6e'
QUEUE='e1255537e6aa03485dcf15b415af903215a58ade30f9d8eecaf6487d0bcb5f96'
T='stage643_conditional_exact_insignificance_convergence_20261208'
def J(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def H(x):return hashlib.sha256(J(x).encode()).hexdigest()
def sha(p):
 with open(p,'rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def req(ok,s):
 if not ok:raise ValueError(s)
def ro(p):return Path(p).resolve().as_uri()+'?immutable=1'
def exact(d):
 a=d['sources']; f=a['formations']; keys={'prefixed_existing_noun','adjectival_nominalization'}
 return set(f)==keys and {v[-2] for v in f.values()}=={'Latin significans'} and {v[-1] for v in f.values()}=={'Latin significare'} and d['reference']=='insignificance\tnoun' and d['source_gloss']==['the state of being insignificant'] and a['source_1813']['minimum_witness']=='sink into insignificance'

def build(base,queue,inputs):
 req((sha(base),sha(queue))==(BASE,QUEUE),'not the exact preceding conditional baseline')
 q=list(map(json.loads,gzip.open(queue,'rt')));req(len(q)==18,'queue extent drift')
 D=json.loads(inputs.read_text());hit={};remaining=[]
 with sqlite3.connect(ro(base),uri=True)as c:
  for x in q:
   k=x['census_key'];d=D.get(k)
   if not d:remaining.append(x);continue
   fam=x['family'];e,=x['prior_roles'];s=x['slot'];src=x['source']
   req(exact(d) and (d['source'],d['family'],d['reference'],d['source_slot_sha256'],d['earlier_role'])==(src,fam,x['reference'],H(s),e),'changed scope or evidence')
   req(x['source_kind']=='primary' and s['status']=='undecided' and not s['holds'] and not s['proofs'],'changed protections')
   req(e['scope_only'] and e['table']=='stage643_v116_exact_sign_de_and_pensio' and e['key']==src[4],'wrong earlier proof')
   assert e['model']=={'et11:family:fac':'stage643:model:fac:en:latin-pivot:significo','et11:family:sign':'stage643:model:sign:en:latin-pivot:significo'}[fam]
   (v,)=c.execute('select payload from stage643_v116_exact_sign_de_and_pensio where model=? and reference=? and reading=?',(e['model'],x['reference'],e['key'])).fetchone()
   req(hashlib.sha256(v.encode()).hexdigest()==d['earlier_role_payload_sha256'],'prior exact documentary proof drift')
   m,b=c.execute('select m.payload,b.model_id from membership m join binding b on m.id=b.membership_id where m.id=?',(d['membership'],)).fetchone()
   u=json.loads(m);req((hashlib.sha256(m.encode()).hexdigest(),u['family'],u['word'],u['documented_first_component'],b)==(d['membership_payload_sha256'],fam,'significance',d['first'],e['model']),'first formative or anchor drift')
   rank={}
   for t in ('stage643_model_rank','stage643_working_rank'):
    p=json.loads(c.execute('select payload from stage643_current_recorded_pool where rank_table=? and model=?',(t,b)).fetchone()[0]);ll=[v for v in p['recorded_competitors'] if v[:2]==['external',x['reference']]];req(len(ll)==1,'exact spelling rank comparator absent')
    rank[t]=dict(current_bound_record=ll[0],documented_representative=p.get('documented_representative'),F_lower=p.get('representative_F_lower'))
   req(rank['stage643_model_rank']==rank['stage643_working_rank'],'rank mirror conflict')
   k2=H(['en',fam,x['reference'],src])
   hit[k2]=dict(d,census_key=k,documentary_model=e['model'],kind='exact_formation_convergence_with_distinct_social_importance_witness',status='documented_formation_admission_and_frequency_separate',preserved_rank=rank,original_meaning_scope_distinct=True,frequency_changed=False,membership_admitted=False,rank_changed=False)
 req(len(hit)==len(D)==2 and len(remaining)==16,'wrong conditional coverage')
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
