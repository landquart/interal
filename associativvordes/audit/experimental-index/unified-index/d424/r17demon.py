import csv,collections,hashlib,json,gzip,sqlite3,tarfile,io,struct
from pathlib import Path
try:import orjson;de=orjson.loads
except ImportError:de=json.loads
A=Path('auxiliary');p=A/'r17-Demonette-relations-local.csv';hh=hashlib.sha256(p.read_bytes()).hexdigest();pairs=collections.defaultdict(dict);lem=collections.defaultdict(set)
for r in csv.DictReader(p.open(),delimiter='\t'):
 for n in '12':lem[r['graph_'+n]].add(r['lid_'+n])
 if r['orientation']=='des2as' and r['complexite']=='simple':
  w,v=r['graph_1'],r['graph_2'];pairs[w][v]=bool(r['def_conc'].strip() or r['rel_sem_n_1'].strip() or r['rel_sem_n_2'].strip()) or pairs[w].get(v,False)
u={};ns={};ix=collections.Counter();U=set();t=tarfile.open(A/'research13/UDer-1.1.tgz');r=gzip.GzipFile(fileobj=t.extractfile('UDer-1.1/fr-Demonette/UDer-1.1-fr-Demonette.tsv.gz'))
for b in r:
 if b.strip():
  v=b.decode().rstrip('\n').split('\t');ns[v[0]]=v[2];ix[v[2]]+=1
  if v[6]:u[v[0]]=v[6]
for ch,pa in u.items():
 w,v=ns[ch],ns[pa]
 if ix[w]==1 and ix[v]==1 and w!=v:U.add((w,v))
d=sqlite3.connect('file:auxiliary/r16-final.sqlite?mode=ro',uri=True);root=Path('/workspace/scratch/61b362d85208/interal641/repo/associativvordes/family-index-v5');C=collections.Counter();uniq=set()
for p,h,n,ov in d.execute("select path,base_blob,N,overlay from v5_evidence_shard where path like 'members/fr/%'"):
 b=(root/p).read_bytes();assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==h;data=de(gzip.decompress(b));offset=0;weak={j for j,m in struct.iter_unpack('<IB',ov) if m&1}
 for fid,g in data.items():
  if len(g)>1:
   loc=collections.defaultdict(list)
   for j,r in enumerate(g):loc[r['word']].append(j)
   for w,js in loc.items():
    if len(js)!=1 or offset+js[0] in weak or len(lem[w])!=1:continue
    for v,sem in pairs.get(w,{}).items():
     if v!=w and len(lem[v])==1 and len(loc.get(v,()))==1 and offset+loc[v][0] not in weak:
      C['matched']+=1;C['overlap_old_UDer']+=(w,v) in U;C['with_sem_field']+=sem;uniq.add((w,v))
  offset+=len(g)
 assert offset==n
C['unique_pairs']=len(uniq);C['source_sha256']=hh;print(C);(A/'r17-demon-aggregate.json').write_text(json.dumps(C))
