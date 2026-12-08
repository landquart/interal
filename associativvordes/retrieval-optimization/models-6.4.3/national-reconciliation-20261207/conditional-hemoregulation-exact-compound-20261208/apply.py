"""Record exact REGUL formation with an independent English usage witness."""
import argparse,gzip,hashlib,itertools,json,shutil,sqlite3
from pathlib import Path
BASE='4f28b650919c8db3781a34ed6f5a34b92e65749dc9bf5cdb60cf981f967eb201'
QUEUE='c825d391c6991ff40b4d990347cf26aa349867857b982dbdf0008bff548e2886'
T='stage643_conditional_exact_hemoregulation_20261208'
def J(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def H(x):return hashlib.sha256(J(x).encode()).hexdigest()
def sha(p):
 with open(p,'rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def req(ok,s):
 if not ok:raise ValueError(s)
def ro(p):return Path(p).resolve().as_uri()+'?immutable=1'
KEY='589a79f79870530f8489b4f3c27ff13089ceead0443f47319e20a98fee34b648'
MODEL='stage643:model:regul:en:latin-pivot:regulo'
MEM='et11:membership:185'
REF='hemoregulation\tnoun'
def exact(d):
 a=d['sources']
 return (d['reference']==REF and d['family']=='et11:family:regul' and
         a['frozen_analysis']['formation']=='hemo- + regulation' and
         a['english_usage']['accession']=='case1055867071' and
         a['english_usage']['native_english_running_prose'] is True and
         a['documented_parent']['chain']==['regulation','regulate','Latin regulo','Latin regula'])
def build(base,queue,inputs):
 req((sha(base),sha(queue))==(BASE,QUEUE),'not the exact preceding conditional baseline')
 q=list(map(json.loads,gzip.open(queue,'rt')));req(len(q)==16,'queue extent drift')
 D=json.loads(inputs.read_text());hit={};remaining=[]
 req(set(D)=={KEY},'unexpected scope')
 with sqlite3.connect(ro(base),uri=True)as c:
  for x in q:
   k=x['census_key'];d=D.get(k)
   if not d:remaining.append(x);continue
   fam=x['family'];s=x['slot'];src=x['source']
   req(exact(d) and (d['source'],d['family'],d['reference'],d['source_slot_sha256'],d['source_gloss'])==(src,fam,x['reference'],H(s),s['glosses']),'changed scope or evidence')
   req(x['source_kind']=='primary' and s['status']=='undecided' and not s['holds'] and not s['proofs'] and not x['prior_roles'],'changed protections or prior decision')
   m,b=c.execute('select m.payload,b.model_id from membership m join binding b on m.id=b.membership_id where m.id=?',(MEM,)).fetchone()
   u=json.loads(m);req((hashlib.sha256(m.encode()).hexdigest(),u['family'],u['word'],u['documented_first_component'],b)==(d['membership_payload_sha256'],fam,'regulation','-ō:denominal_verb',MODEL),'first formative or anchor drift')
   ds=u['source']['dictionary'];req(any('Physiological process' in g for v in ds['senses'] for g in v['glosses']) and any(v['word']=='hemoregulation' for v in ds['derived']),'medical base reading or exact child missing')
   rank={}
   for t in ('stage643_model_rank','stage643_working_rank'):
    row=c.execute('select payload from stage643_current_recorded_pool where rank_table=? and model=?',(t,b)).fetchone();p=json.loads(row[0]) if row else {}
    ll=[v for v in p.get('recorded_competitors',[]) if v[:2]==['external',REF]]
    rank[t]=dict(current_bound_record=ll,documented_representative=p.get('documented_representative'),F_lower=p.get('representative_F_lower'))
   req(rank['stage643_model_rank']==rank['stage643_working_rank'],'rank mirror conflict')
   k2=H(['en',fam,REF,src])
   hit[k2]=dict(d,census_key=k,documentary_model=MODEL,kind='documented_late_technical_compound_with_independent_noun_witness',status='documented_formation_admission_and_frequency_separate',preserved_rank=rank,original_meaning_scope_distinct=True,frequency_changed=False,membership_admitted=False,rank_changed=False)
 req(len(hit)==len(D)==1 and len(remaining)==15,'wrong conditional coverage')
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
