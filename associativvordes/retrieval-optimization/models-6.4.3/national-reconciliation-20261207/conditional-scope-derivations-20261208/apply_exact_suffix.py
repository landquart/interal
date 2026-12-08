"""Shared proof serialization and independent SQLite immutability audit."""
import hashlib,itertools,json,sqlite3
METHODOLOGY='2870f54af9ace3200707fa967fe99b040da825e9eb5dbbeeb6db15b5022a3d4c'
T='stage643_conditional_exact_later_semantic_heads_20261208'
def J(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def H(x):return hashlib.sha256(J(x).encode()).hexdigest()
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def req(ok,err):
 if not ok:raise ValueError(err)
def ro(p):return p.resolve().as_uri()+'?mode=ro&immutable=1'
def derived(first, model):
 return bool(first and first not in ('root','direct','base','zero') and 'direct' not in model.split(':'))
def audit(base,out,expected):
 with sqlite3.connect(ro(out),uri=True)as c:
  c.execute('attach ? as anchor',(ro(base),))
  def schema(db):return dict(c.execute(f"select name,sql from {db}.sqlite_schema where name not like 'sqlite_%'"))
  old,new=schema('anchor'),schema('main')
  req(set(new)-set(old)=={T} and all(new[k]==v for k,v in old.items()),'unexpected schema drift')
  n=0
  for t, in c.execute("select name from anchor.sqlite_schema where type='table' and name not like 'sqlite_%'"):
   order=','.join(str(i+1) for i in range(len(c.execute(f'pragma anchor.table_info("{t}")').fetchall())))
   query='select * from {}."'+t+'" order by '+order
   req(all(x==y for x,y in itertools.zip_longest(c.execute(query.format('anchor')),c.execute(query.format('main')))),('changed original table',t));n+=1
  req(dict(c.execute('select * from '+T))=={k:J(v)for k,v in expected.items()},'plan mismatch')
  req(c.execute('pragma quick_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
  return n
