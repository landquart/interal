import subprocess,urllib.request as u,hashlib,concurrent.futures as ft,json,csv,collections,sqlite3,gzip,tarfile,struct,time
import os
from pathlib import Path
try:import orjson;de=orjson.loads
except ImportError:de=json.loads
A=Path('auxiliary');p=A/'research13/morphynet';sha='378144f64df58c78db5245af19d16a511ccecf3a';Q={'en':'eng','de':'deu','fr':'fra','it':'ita','ru':'rus','es':'spa'}
def source(k):
 l,t=k;path=f'{t}/{t}.derivational.v1.tsv';q=p/path;ref=subprocess.check_output(['git','-C',str(p),'rev-parse','HEAD:'+path],text=True).strip()
 if q.is_file():b=q.read_bytes()
 else:
  url='https://raw.githubusercontent.com/kbatsuren/MorphyNet/'+sha+'/'+path
  with u.urlopen(url,timeout=30) as r:b=r.read(35_000_001)
  assert len(b)<=35000000;q.parent.mkdir(exist_ok=True);q.write_bytes(b)
 assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==ref
 return l,{'file':path,'sha256':hashlib.sha256(b).hexdigest(),'blob':ref,'bytes':len(b)}
with ft.ThreadPoolExecutor(4) as e:meta=dict(e.map(source,Q.items()))
print('FILES',meta,flush=True)
root=Path(os.environ.get('D424_V5_ROOT','/workspace/scratch/61b362d85208/interal641/repo/associativvordes/family-index-v5'));d=sqlite3.connect('file:'+os.environ.get('D424_SQLITE','auxiliary/r17-final.sqlite')+'?mode=ro',uri=True);loc=sqlite3.connect(A/'r18-formal-private.sqlite');loc.execute('create table if not exists morphynet(shard text,child_ordinal integer,parent_ordinal integer,source_row integer,family text,child_lemma_id text,parent_lemma_id text,in_uder integer,primary key(shard,child_ordinal,parent_ordinal))')
stats={};start=time.monotonic()
for l in Q:
 dset=d.execute('select resource from morph_source_r17 where language=?',(l,)).fetchone()[0];tf=tarfile.open(A/'research13/UDer-1.1.tgz');nodes={};edges={};wc=collections.Counter()
 for b in gzip.GzipFile(fileobj=tf.extractfile(f'UDer-1.1/{dset}/UDer-1.1-{dset}.tsv.gz')):
  if not b.strip():continue
  v=b.decode().split('\t');nodes[v[0]]=v[2];wc[v[2]]+=1
  if v[6]:edges[v[0]]=v[6]
 U={(nodes[child],nodes[parent]) for child,parent in edges.items() if nodes[child]!=nodes[parent] and wc[nodes[child]]==wc[nodes[parent]]==1};tf.close()
 M=collections.defaultdict(dict);dup=set();cnt=0
 for idx,r in enumerate(csv.reader(open(p/meta[l]['file']),delimiter='\t'),1):
  if len(r)<4 or r[0]==r[1]:continue
  cnt+=1; child,parent=r[1],r[0];e=M[child].get(parent)
  if e and e[1:3]!=r[2:4]:dup.add((child,parent))
  elif not e:M[child][parent]=[idx]+r[2:4]
 tot=seen=both=0;unique=set()
 for path,h,n,ov in d.execute("select path,base_blob,N,overlay from v5_evidence_shard where path like ? order by path",('members/'+l+'/%',)):
  b=(root/path).read_bytes();assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==h;mm=de(gzip.decompress(b));offset=0;weak={i for i,m in struct.iter_unpack('<IB',ov) if m&1};out=[]
  for fid,g in mm.items():
   if len(g)>1:
    slot=collections.defaultdict(list)
    for j,a in enumerate(g):slot[a['word']].append(j)
    for w,js in slot.items():
     if len(js)!=1 or offset+js[0] in weak:continue
     for par,r in M.get(w,{}).items():
      if (w,par) in dup or len(slot.get(par,()))!=1 or offset+slot[par][0] in weak:continue
      j=js[0];k=slot[par][0];ovl=(w,par) in U;out.append((path,offset+j,offset+k,r[0],fid,g[j]['lemma_id'],g[k]['lemma_id'],int(ovl)));both+=ovl;seen+=1;unique.add((w,par))
   offset+=len(g)
  assert offset==n;tot+=n;loc.executemany('insert or ignore into morphynet values(?,?,?,?,?,?,?,?)',out)
 loc.commit();n=loc.execute("select count(*) from morphynet where shard like ?",('members/'+l+'/%',)).fetchone()[0];assert n==seen
 stats[l]={'source_nonreflexive_rows':cnt,'checked_v5_members':tot,'address_pairs':seen,'unique_word_pairs':len(unique),'shared_with_UDer_same_addresses':both};print(l,stats[l],flush=True)
(A/'r18-morph-agg.json').write_text(json.dumps({'sources':meta,'stats':stats,'elapsed':time.monotonic()-start}));print('DONE',flush=True)
