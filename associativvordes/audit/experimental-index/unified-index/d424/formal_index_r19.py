"""D424 independent read-only lookup + opt-in local materialization. Standard library only.
Public data: directly query preinstalled Apache-2.0 RU child/parent identities. Optional MorphyNet: user's own licensed TSVs; local output only, never published by this script.
Example: python formal_index_r19.py build --index d424-index.sqlite --members path/to/family-index-v5 --morphynet path/to/MorphyNet --out my-local.sqlite
         python formal_index_r19.py lookup --index my-local.sqlite --members path/to/family-index-v5 --shard members/ru/00.json.gz --ordinal 1007
"""
import argparse,collections,csv,gzip,hashlib,json,os,sqlite3,sys,tempfile,time
from pathlib import Path
try:import orjson;loads=orjson.loads
except ImportError:loads=json.loads
from struct import iter_unpack
def connect(p):return sqlite3.connect(Path(p).resolve().as_uri()+'?mode=ro',uri=True)
def has(d,t):return bool(d.execute('select 1 from sqlite_master where name=?',(t,)).fetchone())
def member(d,root,path):
 r=d.execute('select N,base_blob,live_blob,route_order_sha256,overlay from v5_evidence_shard where path=?',(path,)).fetchone()
 if not r:raise ValueError('unregistered shard')
 n,base,live,h,ov=r;b=(root/path).read_bytes();git=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
 if git not in (base,live):raise ValueError('unregistered member bytes — refuse stale/foreign index')
 g=loads(gzip.decompress(b));v=hashlib.sha256();ct=0
 for fid,rows in g.items():
  for row in rows:v.update((fid+'\t'+row['lemma_id']+'\n').encode());ct+=1
 if n!=ct or v.hexdigest()!=h:raise ValueError('membership identity/order mismatch')
 return g,{j for j,m in iter_unpack('<IB',ov) if m&1},('live' if git==live else 'base')
def sources(d,root,l):
 path,sh,n,raw=d.execute('select source_file,source_sha256,bytes,source_blob from six_language_morphynet_r18 where lang=?',(l,)).fetchone();file=root/path;b=file.read_bytes()
 if len(b)!=n or hashlib.sha256(b).hexdigest()!=sh or hashlib.sha1(b'blob '+str(n).encode()+b'\0'+b).hexdigest()!=raw:raise ValueError('unregistered source: '+path)
 M=collections.defaultdict(dict);dup=set()
 with file.open(encoding='utf-8') as f:
  for z,s in enumerate(csv.reader(f,delimiter='\t'),1):
   if len(s)<4 or s[0]==s[1]:continue
   w,p=s[1],s[0];prev=M[w].get(p)
   if prev and prev[1:]!=s[2:4]:dup.add((w,p))
   elif not prev:M[w][p]=[z]+s[2:4]
 return M,dup
def direct(p,groups,weak,src):
 M,dup=src;offset=0
 for fid,rows in groups.items():
  if len(rows)>1:
   words=collections.defaultdict(list)
   for j,r in enumerate(rows):words[r['word']].append(j)
   for child,js in words.items():
    if len(js)!=1 or offset+js[0] in weak:continue
    for parent,r in M.get(child,{}).items():
     kp=words.get(parent,[])
     if (child,parent) in dup or len(kp)!=1 or offset+kp[0] in weak:continue
     j=js[0];k=kp[0];yield p,offset+j,offset+k,fid,rows[j]['lemma_id'],rows[k]['lemma_id'],r[0]
  offset+=len(rows)
VIEW="""create view if not exists formal_route_lookup as
 select shard,child_ordinal,parent_ordinal,family,child_lemma_id,parent_lemma_id,'UDer:DerivBase.Ru' as source,external_child_id||'->'||external_parent_id as source_coordinate from exact_ru_derivation_r17
 union all select shard,child_ordinal,parent_ordinal,family,child_lemma_id,parent_lemma_id,'MorphyNet',cast(source_row as text) from licensed_morphynet_route_local"""
DDL="""create table if not exists licensed_morphynet_route_local(shard text,child_ordinal integer,parent_ordinal integer,family text,child_lemma_id text,parent_lemma_id text,source_row integer,primary key(shard,child_ordinal,parent_ordinal))"""
def build(a):
 out=a.out.resolve()
 if out.exists():raise ValueError('output exists, refusing replacement')
 src=connect(a.index);dest=None;tmp=None;t=time.monotonic()
 try:
  handle,tmp=tempfile.mkstemp(prefix='.D424-formal-',suffix='.sqlite',dir=out.parent);os.close(handle);dest=sqlite3.connect(tmp);src.backup(dest);dest.execute(DDL);dest.execute(VIEW)
  if dest.execute('select count(*) from licensed_morphynet_route_local').fetchone()[0]:raise ValueError('source already hydrated; use it directly')
  for lang,n in src.execute('select lang,filtered_address_pairs from six_language_morphynet_r18 order by lang'):
   s=sources(src,a.morphynet,lang);count=0
   for p, in src.execute('select path from v5_evidence_shard where path like ? order by path',('members/'+lang+'/%',)):
    g,weak,which=member(src,a.members,p);edges=list(direct(p,g,weak,s));dest.executemany('insert into licensed_morphynet_route_local values(?,?,?,?,?,?,?)',edges);count+=len(edges)
   if n!=count:raise ValueError(('wrong total for language',lang,n,count))
   print(lang,count,flush=True)
  if dest.execute('select count(*) from formal_route_lookup').fetchone()[0]!=101785:raise ValueError('unexpected unified evidence count (not unique addresses)')
  if dest.execute('pragma integrity_check').fetchone()!=('ok',) or dest.execute('pragma foreign_key_check').fetchone():raise ValueError('database integrity check failed')
  dest.commit();dest.close();dest=None;os.link(tmp,out);print(json.dumps({'seconds':round(time.monotonic()-t,2),'bytes':out.stat().st_size,'formal_source_records':101785,'semantic_join_performed':False}))
 finally:
  src.close()
  if dest:dest.close()
  if tmp and os.path.exists(tmp):os.unlink(tmp)
def lookup(a):
 d=connect(a.index);p=a.shard;j=a.ordinal;g,weak,source=member(d,a.members,p);flat=[(k,x) for k,rs in g.items() for x in rs]
 if not 0<=j<len(flat):raise ValueError('ordinal outside registered shard')
 if has(d,'formal_route_lookup'):rows=d.execute('select parent_ordinal,family,child_lemma_id,parent_lemma_id,source,source_coordinate from formal_route_lookup where shard=? and child_ordinal=?',(p,j)).fetchall()
 else:rows=[(k,f,c,q,'UDer:DerivBase.Ru',str(ch)+'->'+str(pa)) for k,f,c,q,ch,pa in d.execute('select parent_ordinal,family,child_lemma_id,parent_lemma_id,external_child_id,external_parent_id from exact_ru_derivation_r17 where shard=? and child_ordinal=?',(p,j))]
 if a.morphynet and not (has(d,'licensed_morphynet_route_local') and d.execute('select 1 from licensed_morphynet_route_local limit 1').fetchone()):
  for path,i,k,f,c,q,z in direct(p,g,weak,sources(d,a.morphynet,p.split('/')[1])):
   if i==j:rows.append((k,f,c,q,'MorphyNet',str(z)))
 hits=[]
 for k,f,c,q,db,ptr in rows:
  if j in weak or k in weak or flat[j][0]!=f or flat[k][0]!=f or flat[j][1]['lemma_id']!=c or flat[k][1]['lemma_id']!=q:raise ValueError('form-identity mismatch')
  hits.append({'child':flat[j][1]['word'],'parent':flat[k][1]['word'],'parent_ordinal':k,'source':db,'pointer':ptr,'evidence':'reported formal relation','semantic_approval':False})
 print(json.dumps({'shard_version':source,'family':flat[j][0],'word':flat[j][1]['word'],'searchable':True,'source_records':hits},ensure_ascii=False))
if __name__=='__main__':
 a=argparse.ArgumentParser();z=a.add_subparsers(dest='command',required=True)
 for c in ['build','lookup']:
  b=z.add_parser(c);b.add_argument('--index',type=Path,required=True);b.add_argument('--members',type=Path,required=True);b.add_argument('--morphynet',type=Path,required=c=='build')
  if c=='build':b.add_argument('--out',type=Path,required=True)
  else:b.add_argument('--shard',required=True);b.add_argument('--ordinal',type=int,required=True)
 x=a.parse_args();(build if x.command=='build' else lookup)(x)
