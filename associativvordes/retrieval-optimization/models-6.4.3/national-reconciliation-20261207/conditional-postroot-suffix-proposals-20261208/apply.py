"""Admit exact conditional formation evidence, without adding membership or changing rank."""
import argparse,collections,gzip,hashlib,itertools,json,re,shutil,sqlite3
from pathlib import Path
BASE='65dc32dd2730c940f0da08edb1f0f331fd31b25ec983caa93b98f4321ade82ae'
QUEUE='ab41e073af2eef8161817d47d91d82f2f522a2bb1297d000aa5df45712e6a0db'
METH='2870f54af9ace3200707fa967fe99b040da825e9eb5dbbeeb6db15b5022a3d4c'
T='stage643_conditional_exact_postroot_suffix_proposals_20261208'
def J(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def H(x):return hashlib.sha256(J(x).encode()).hexdigest()
def sha(p):
 with open(p,'rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def req(ok,s):
 if not ok:raise ValueError(s)
def ro(p):return Path(p).resolve().as_uri()+'?immutable=1'

def validate_boundary(d):
 b=d['immediate_boundary']; h=b['earlier_head']; suffix=b['suffix']
 w,pos=d['reference'].split('\t')
 return h.endswith(b['root_variant']) and w==h+suffix[1:] and pos=='noun' and suffix in ('-er','-ee','-ate') and b['other_affixes_not_erased'] and not any(d[v] for v in ('admission','ranking_changed','frequency_changed'))
def build(base,queue,inputs):
 req((sha(base),sha(queue))==(BASE,QUEUE),'wrong exact proposal state')
 q=list(map(json.loads,gzip.open(queue,'rt')));req(len(q)==34,'queue size mismatch')
 D=json.loads(inputs.read_text());a=[]
 with sqlite3.connect(ro(base),uri=True)as c:
  for x in q:
   s=x['source']; k=x['census_key']+':'+str(s[2])
   if k not in D:continue
   d=D[k]; req((x['census_key'],s,x['family'],x['reference'],x['slot']['glosses'])==(d['census_key'],d['source'],d['family'],d['reference'],d['source_gloss']),'changed exact source')
   req(validate_boundary(d) and x['source_kind']=='primary' and x['slot']['status']=='undecided' and not x['slot']['holds'] and not x['slot']['proofs'],'changed boundary or scope protected')
   e=d['earlier_member'];m,b=c.execute('select m.payload,b.model_id from membership m join binding b on m.id=b.membership_id where m.id=?',(e['scope'],)).fetchone()
   m=json.loads(m);req((H(m),m['family'],m['word'],b)==(e['member_sha256'],d['family'],d['immediate_boundary']['earlier_head'],e['model']),'earlier archived comparator or root changed')
   a.append((H([x['language'],x['family'],x['reference'],s]),d | dict(methodology_sha256=METH,original_slot_sha256=H(x['slot']))))
 req(len(a)==len(D)==4,'unmatched proposal scopes')
 return sorted(a),q,[]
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
