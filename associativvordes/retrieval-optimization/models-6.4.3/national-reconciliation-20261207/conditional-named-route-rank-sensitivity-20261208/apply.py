"""Apply exact negative evidence and alternate-route receipts without assigning models."""
import argparse,collections,gzip,hashlib,itertools,json,re,shutil,sqlite3
from pathlib import Path
BASE='6ddebe55e03c8f4ef0d88d2efc3b1ce631a7d181cdd6a826a37abe5ae66d151c'
QUEUE='7e7388faf1ced54edb44b8a4dd8c9c3153392bc49064884add2b30a127c8c1f5'
METH='2870f54af9ace3200707fa967fe99b040da825e9eb5dbbeeb6db15b5022a3d4c'
T='stage643_conditional_alternative_named_rank_impact_20261208'
def J(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def H(x):return hashlib.sha256(J(x).encode()).hexdigest()
def sha(p):
 with open(p,'rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def req(ok,s):
 if not ok:raise ValueError(s)
def ro(p):return Path(p).resolve().as_uri()+'?immutable=1'


def validate_boundary(d):
 r=d['route_comparison']
 f=lambda x: bool(x['documented_representative'] and x['lower_F'] is not None and x['typed_upper_F'] < x['lower_F'])
 return (d['disposition']=='remain_open' and
 not any(d[k] for k in ('admission','ranking_changed','frequency_changed')) and
 (d['reference'],d['family'],d['source'][4],d['source'][2])==(r['reference'],r['family'],r['stable_sense_id'],r['source_slot']) and
 len(r['routes'])==2 and all(f(v)==v['strict_below'] for v in r['routes']) and
 r['strict_below_all_named']==all(f(v)for v in r['routes']))

def build(base,queue,inputs):
 req((sha(base),sha(queue))==(BASE,QUEUE),'wrong exact ledger state')
 q=list(map(json.loads,gzip.open(queue,'rt')));req(len(q)==21,'queue size mismatch')
 D=json.loads(inputs.read_text());a=[]
 for x in q:
  s=x['source'];k=x['census_key']+':'+str(s[2])
  if k not in D:continue
  d=D[k]; req((x['census_key'],s,x['family'],x['reference'],x['slot']['glosses'],H(x['slot']))==(d['census_key'],d['source'],d['family'],d['reference'],d['source_gloss'],d['source_slot_sha256']),'changed exact source')
  req(validate_boundary(d) and x['slot']['status']=='undecided','decision or metrics changed')
  with sqlite3.connect(ro(base),uri=True)as c:
   for r in d['route_comparison']['routes']:
    ms={t:json.loads(p) for t,p in c.execute('select rank_table,payload from stage643_current_recorded_pool where model=?',(r['model'],))}
    req(set(ms)=={'stage643_model_rank','stage643_working_rank'},'missing rank mirror')
    req(all((m['representative_F_lower'],m['documented_representative'],m['family'],m['language'])==(r['lower_F'],r['documented_representative'],x['family'],'en') for m in ms.values()),'rank anchor differs')
    if r['margin_F'] is not None:req(r['lower_F']-r['typed_upper_F']==r['margin_F'],'bad margin')
   r=d['route_comparison']['routes'][0]; j=json.loads(c.execute("select payload from stage643_current_recorded_pool where model=? and rank_table='stage643_model_rank'",(r['model'],)).fetchone()[0])
   req([v[3] for v in j['recorded_competitors'] if v[0]=='external' and v[1]==x['reference']]==[r['typed_upper_F']] and all(y['typed_upper_F']==r['typed_upper_F'] for y in d['route_comparison']['routes']),'archived typed cap mismatch')
  a.append((H([x['language'],x['family'],x['reference'],s]),d | dict(methodology_sha256=METH)))
 req(len(a)==len(D)==4,'unmatched ledger scopes')
 return sorted(a),q,sorted(D)
def audit(base,out,proofs):
 with sqlite3.connect(ro(out),uri=True)as c:
  c.execute('attach ? as anchor',(ro(base),))
  def sc(db):return dict(c.execute(f"select name,sql from {db}.sqlite_schema where name not like 'sqlite_%'"))
  old,new=sc('anchor'),sc('main');req(set(new)-set(old)=={T} and all(new[k]==v for k,v in old.items()),'schema drift')
  n=0
  for t, in c.execute("select name from anchor.sqlite_schema where type='table' and name not like 'sqlite_%'"):
   cols=c.execute('pragma anchor.table_info("'+t+'")').fetchall()
   order=','.join(str(i+1) for i in range(len(cols)))
   sql='select * from {}."'+t+'" order by '+order
   req(all(a==b for a,b in itertools.zip_longest(c.execute(sql.format('anchor')),c.execute(sql.format('main')))),'original table changed: '+t)
   n+=1
  req(dict(c.execute('select * from '+T))=={k:J(v)for k,v in proofs},'wrong scope output')
  req(c.execute('pragma quick_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
 return n
def main():
 p=argparse.ArgumentParser()
 for a in ('base','queue','input'):p.add_argument('--'+a,type=Path,required=True)
 for a in ('out','audit','remainder'):p.add_argument('--'+a,type=Path)
 a=p.parse_args();h,q,held=build(a.base,a.queue,a.input)
 if a.out:
  tmp=a.out.with_suffix('.tmp');req(h and not a.out.exists() and not tmp.exists(),'nothing proved or output exists')
  shutil.copyfile(a.base,tmp)
  try:
   with sqlite3.connect(tmp)as c:
    c.execute('create table '+T+'(id text primary key,payload text not null) without rowid')
    c.executemany('insert into '+T+' values(?,?)',[(k,J(v))for k,v in h])
   tmp.replace(a.out)
  finally:tmp.unlink(missing_ok=True)
 if a.remainder:shutil.copyfile(a.queue,a.remainder)
 print(J(dict(scope_count=len(h),proofs=dict(h),remaining=len(q),held=held,original_tables_validated=audit(a.base,a.audit,h) if a.audit else None,target_sha256=sha(a.out or a.audit) if a.out or a.audit else None)))
if __name__=='__main__':main()
