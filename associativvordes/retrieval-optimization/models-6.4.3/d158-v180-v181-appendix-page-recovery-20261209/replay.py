"""Recover and verify the ten complete appendices from pinned SQLite page deltas."""
import gzip, zipfile, struct, hashlib, json, sqlite3
from pathlib import Path
from collections import Counter
import sys
if not __debug__: raise RuntimeError('Run without -O: verification checks are required')
if len(sys.argv)!=4: raise SystemExit('Usage: python replay.py V180.zip V181.zip NEW_OUTPUT_DIR')
archive_paths=dict(zip((180,181),map(Path,sys.argv[1:3])))
w=Path(sys.argv[3]).resolve()
w.mkdir(parents=True,exist_ok=False)
hashes=['00f27f84a351eef1e675f769a5123a1e4cd2ea211ff94fce7fae2a6b62e7ab51','84f132356f5518ecffd935ffbff11503668888a083e082f4ee205740c0c8b6bf']
pages={}
for version,sha in zip((180,181),hashes):
 with zipfile.ZipFile(archive_paths[version]) as z:
  s=z.read(f'v{version}-from-v{version-1}-less.delta.gz')
 assert hashlib.sha256(s).hexdigest()==sha
 d=gzip.decompress(s); m=b'INTERAL643\0PAGEDELTA\1'; assert d.startswith(m)
 n,=struct.unpack_from('>I',d,len(m));off=len(m)+4+n
 h=json.loads(d[len(m)+4:off])
 assert h['page_size']==4096 and len(d)-off==4100*h['changed_or_added_pages']
 vals={i:d[j+4:j+4100] for j in range(off,len(d),4100) for i, in [struct.unpack_from('>I',d,j)]}
 pages.update(vals)
 assert 0 in vals and sorted(vals)==list(vals) and 0<=min(vals)<=max(vals)<h['output_bytes']//4096
def hdr(page):
 d=pages[page-1]; off=100 if page==1 else 0
 typ,free,n,ptr,frag=struct.unpack_from('>BHHHB',d,off)
 return typ,n,off+(12 if typ in [2,5] else 8),struct.unpack_from('>I',d,off+8)[0] if typ in [2,5] else None
def var(b,p):
 x=0
 for i in range(9):
  c=b[p+i]
  if i==8: return (x<<8)|c,p+9
  x=(x<<7)|(c&127)
  if c<128: return x,p+i+1
def walk(root):
 hole=[]; leaves=[]; visited=set()
 def f(page):
  if page-1 not in pages: hole.append(page);return
  assert page not in visited;visited.add(page)
  typ,n,p,rt=hdr(page);b=pages[page-1]
  cs=struct.unpack_from(f'>{n}H',b,p)
  if typ==5:
   for c in cs: f(struct.unpack_from('>I',b,c)[0])
   f(rt)
  elif typ==13: leaves.append((page,cs))
  else: raise ValueError((page,typ))
 f(root)
 return leaves,hole
def table_records(root):
 leaves,hole=walk(root); out=[]
 for page,cells in leaves:
  for c in cells:
   b=pages[page-1]; L,c=var(b,c); rowid,c=var(b,c)
   U=4096; M=(U-12)*32//255-23; K=M+(L-M)%(U-4)
   p=L if L<=U-35 else K if K<=U-35 else M
   pay=b[c:c+p]
   left=L-p;seen=set()
   if left: nxt=struct.unpack_from('>I',b,c+p)[0]
   while left:
    if nxt-1 not in pages:
     hole.append(nxt);break
    assert nxt not in seen;seen.add(nxt)
    b2=pages[nxt-1]; part=min(4092,left);pay+=b2[4:4+part]
    nxt=struct.unpack_from('>I',b2,0)[0];left-=part
   if left: continue
   h,p=var(pay,0); types=[]
   while p<h:
    t,p=var(pay,p);types.append(t)
   out.append((rowid, rec_item(pay,h,types)))
 return out, sorted(set(hole))
def rec_item(b,p,ts):
 out=[]
 for t in ts:
  if t==0: out.append(None);continue
  if t in (8,9):out.append(t-8);continue
  if t<=7:
   n=[0,1,2,3,4,6,8,8][t];x=b[p:p+n]
   out.append(struct.unpack('>d',x)[0] if t==7 else int.from_bytes(x,'big',signed=True));p+=n;continue
  n=(t-12)//2
  x=b[p:p+n];p+=n
  out.append(x.decode() if t%2 else x)
 assert p==len(b)
 return out
r,holes=table_records(1)
selected={v[1]:(v[3],v[4]) for row,v in r if v[1].startswith(('stage643_v180_','stage643_v181_'))}
def ix(root):
 seen=set();rows=[]
 def nxt(p):
  assert p not in seen;seen.add(p)
  typ,n,off,right=hdr(p)
  b=pages[p-1]
  assert typ in (2,10)
  for c in struct.unpack_from(f'>{n}H',b,off):
   if typ==2:
    nxt(struct.unpack_from('>I',b,c)[0]);c+=4
   l,c=var(b,c)
   U=4096;m=(U-12)*32//255-23;x=(U-12)*64//255-23;k=m+(l-m)%(U-4)
   local=l if l<=x else k if k<=x else m
   pay=b[c:c+local]; rest=l-local
   if rest: op=struct.unpack_from('>I',b,c+local)[0]
   while rest:
    assert op not in seen;seen.add(op)
    ob=pages[op-1];op=struct.unpack_from('>I',ob,0)[0]; n=min(rest,U-4)
    pay+=ob[4:4+n];rest-=n
   end,q=var(pay,0); types=[]
   while q<end:
    v,q=var(pay,q);types.append(v)
   rows.append(tuple(rec_item(pay,end,types)))
  if typ==2: nxt(right)
 nxt(root)
 assert rows==sorted(set(rows))
 return rows, seen
dst=w/'table-pages.sqlite'; dst.unlink(missing_ok=True)
seed=sqlite3.connect(dst)
for k,(root,ddl) in selected.items():seed.execute(ddl)
seed.execute('PRAGMA writable_schema=ON')
for k,(root,ddl) in selected.items(): seed.execute('UPDATE sqlite_master SET rootpage=? WHERE name=?',(root,k))
seed.commit();seed.close()
with dst.open('r+b') as out:
 for i,b in sorted(pages.items()):
  if not i: continue
  out.seek(i*4096);out.write(b)
 out.truncate(h['output_bytes'])
 out.seek(28);out.write(struct.pack('>I',h['output_bytes']//4096))
sql=sqlite3.connect(dst.as_uri()+'?mode=ro&immutable=1',uri=True)
ret={}
portable=sqlite3.connect(w/'RECOVERED_ONLY.sqlite')
for _,ddl in selected.values(): portable.execute(ddl)
remaining=[]
proofs=[]
for k,(root,ddl) in selected.items():
 a,used=ix(root)
 b=sql.execute(f'SELECT id,payload FROM {k} ORDER BY id').fetchall()
 assert a==b
 da=hashlib.sha256()
 for x in a:da.update((json.dumps(x,ensure_ascii=False,separators=(',',':'))+'\n').encode())
 print(k,len(a),len(used),da.hexdigest())
 ret[k]=(len(a),len(used),da.hexdigest())

 portable.executemany(f'INSERT INTO {k} VALUES (?,?)',a)
 if k=='stage643_v181_reconciled_census':
  for k0,raw in a:
   r=json.loads(raw)
   remaining.extend({'census_key':k0,'family':r['family'],'language':r['language'],'reference':r['reference'],'slot':s}
                  for s in r['slots'] if s['status']=='undecided')
 if k=='stage643_v181_supplementary_review':
  remaining.extend(r for _,raw in a if (r:=json.loads(raw))['slot']['status']=='undecided')
 if k=='stage643_v181_exact_donor_and_scope_proofs':
  proofs.extend(json.loads(raw) for _,raw in a)
def j(x):
 return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
with zipfile.ZipFile(archive_paths[181]) as z:
 q=z.read('v181/remaining.jsonl.gz')
 assert hashlib.sha256(q).hexdigest()=='b6ed6ea3ababfe366abef6a1e14aab7e399151af0972e683d98bd8e00ce380ae'
 assert Counter(map(j,remaining))==Counter(map(j,map(json.loads,gzip.decompress(q).splitlines())))
 assert proofs==list(map(json.loads,gzip.decompress(z.read('v181/proofs.jsonl.gz')).splitlines()))
assert len(selected)==10 and len(remaining)==551 and len(proofs)==50
portable.execute('CREATE TABLE recovery_scope(note text NOT NULL)')
portable.execute('INSERT INTO recovery_scope VALUES (?)',('Exact V180/V181 appendix tables only; not a full catalog, no active registry or ranks.',))
portable.commit()
assert portable.execute('PRAGMA integrity_check').fetchall()==[('ok',)]
portable.close()
sql.close()
dst.unlink()
out={'base_database_required_for_full_recovery':True,
     'synthetic_catalog_not_full_database':True,
     'original_catalog_pages_not_available':len(holes),
     'published_remaining_projection_multiset_matched':len(remaining),
     'published_new_proofs_matched_in_order':len(proofs),
     'tables':{k:dict(zip(('rows','exact_pages','ordered_pair_sha256'),v)) for k,v in ret.items()},
     'verification':'Independent SQLite row extraction and direct b-tree extraction; portable output passed integrity_check',
     'portable_sqlite_sha256':hashlib.sha256((w/'RECOVERED_ONLY.sqlite').read_bytes()).hexdigest()}
(w/'receipt.json').write_text(json.dumps(out,indent=2,sort_keys=True)+'\n')
