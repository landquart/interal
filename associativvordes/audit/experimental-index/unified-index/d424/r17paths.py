"""Open the six independently acquired UDer resources locally; export only Apache-2.0 RU coordinates plus aggregates for other licenses. No text, NC/SA rows or unlicensed dictionaries."""
import zipfile,gzip,json,hashlib,sqlite3,struct,io,csv,tarfile,collections,time
from pathlib import Path
try:import orjson;dec=orjson.loads
except ImportError:dec=json.loads
D=sqlite3.connect('file:auxiliary/r16-final.sqlite?mode=ro',uri=True);root=Path('/workspace/scratch/61b362d85208/interal641/repo/associativvordes/family-index-v5')
T=time.monotonic();arc='auxiliary/research13/UDer-1.1.tgz';names={'de':'de-DErivBase','en':'en-CatVar','es':'es-DeriNetES','fr':'fr-Demonette','it':'it-DerIvaTario','ru':'ru-DerivBaseRU'};stats={};pub=[];meta={};D1=tarfile.open(arc)
for l,res in names.items():
 pre='UDer-1.1/'+res+'/';gz=D1.extractfile(pre+'UDer-1.1-'+res+'.tsv.gz').read();meta[l]=[res,hashlib.sha256(gz).hexdigest(),D1.extractfile(pre+'LICENSE').read().decode().splitlines()[0]];nodes={};parents={};ix=collections.defaultdict(list)
 for b in gzip.decompress(gz).splitlines():
  if not b.strip():continue
  v=b.decode().split('\t');nodes[v[0]]=(v[2],v[3]);ix[v[2]].append(v[0])
  if v[6]:parents[v[0]]=v[6]
 pair=collections.defaultdict(dict)
 for ch,pa in parents.items():
  w,cp=nodes[ch];v,pp=nodes[pa]
  if not w or not v or w==v or len(ix[w])!=1 or len(ix[v])!=1:continue
  pair[w][v]=(ch,pa,cp,pp)
 morp={}
 if l=='es':
  for r in csv.reader(open('auxiliary/research13/morphynet/spa/spa.derivational.v1.tsv'),delimiter='\t'):
   if len(r)>=4 and r[0]!=r[1]:morp.setdefault(r[1],set()).add(r[0])
 count=collections.Counter();seen=set()
 for path,h,live,nn,ov in D.execute("select path,base_blob,live_blob,N,overlay from v5_evidence_shard where path like ? order by path",('members/'+l+'/%',)):
  b=(root/path).read_bytes();assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\x00'+b).hexdigest()==h
  data=dec(gzip.decompress(b));weak={j for j,m in struct.iter_unpack('<IB',ov) if m&1};off=0
  for fid,g in data.items():
   if len(g)>1:
    loc=collections.defaultdict(list)
    for j,x in enumerate(g):loc[x['word']].append(j)
    for w,js in loc.items():
     if len(js)!=1:continue
     j=js[0]
     if off+j in weak:continue
     for v in pair.get(w,{}).keys()|morp.get(w,set()):
      if len(loc.get(v,()))!=1:continue
      k=loc[v][0]
      if off+k in weak:continue
      u=v in pair.get(w,{});m=v in morp.get(w,set());count['UDer']+=u;count['MorphyNet']+=m;count['both']+=u and m;seen.add((w,v))
      if l=='ru' and u:
       ch,pa,cp,pp=pair[w][v];pub.append([path,off+j,off+k,fid,g[j]['lemma_id'],g[k]['lemma_id'],ch,pa,cp,pp])
   off+=len(g)
  assert off==nn;count['shards']+=1;count['members']+=off
 count['unique_word_pairs']=len(seen);stats[l]=dict(count);print(l,stats[l],round(time.monotonic()-T),flush=True)
json.dump({'stats':stats,'resources':meta,'ru_coordinates':pub,'elapsed':time.monotonic()-T},open('auxiliary/r17-paths-local.json','w'))
