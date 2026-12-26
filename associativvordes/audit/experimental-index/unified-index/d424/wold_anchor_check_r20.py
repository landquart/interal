from pathlib import Path
import sqlite3,json,gzip,hashlib,struct,collections
A=Path('auxiliary');P=A/'r20refs';d=sqlite3.connect('file:auxiliary/r19-final.sqlite?mode=ro',uri=True);root=Path('/workspace/scratch/61b362d85208/interal641/repo/associativvordes/family-index-v5')
x=json.load(open(P/'scope-join-private.json'))['WOLD'];F={r['id']:r for r in x['records']};mp={'French (Anglo-Norman)':'xno','Middle French':'frm','French':'fr','Latin':'la','Vulgar Latin':'la-vul'}
w=collections.defaultdict(list)
for e in x['borrow']:
 a=F[e['target']];w[a['w']].append((mp[e['source_lang']],e['source_word'],e['pointer'],a['id'],a['parameter']))
hits=[]
for f in sorted((root/'families').glob('*.json.gz')):
 z=json.load(gzip.open(f));xs=[]
 for fid,o in z.items():
  for k,ev in enumerate(o.get('relation_evidence',[])):
   src=ev.get('word')
   if ev.get('language')!='en' or src not in w or ev.get('depth')!=1 or not ev.get('mergeAllowed') or ev.get('reviewRequired'):continue
   for l,parent,ptr,form,sense in w[src]:
    if (l,parent)==(ev.get('sourceLang'),ev.get('term')):xs.append((fid,k,src,l,parent,ptr,form,sense))
 if not xs:continue
 path='members/en/'+f.name;b=(root/path).read_bytes();n,blob,live,sha,ov=d.execute('select N,base_blob,live_blob,route_order_sha256,overlay from v5_evidence_shard where path=?',(path,)).fetchone();assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest() in (blob,live)
 match=collections.defaultdict(list)
 for h in xs:match[h[0],h[2]].append(h)
 H=hashlib.sha256();off=0;weak={j for j,m in struct.iter_unpack('<IB',ov) if m&1}
 for fid,gr in json.loads(gzip.decompress(b)).items():
  for r in gr:
   H.update((fid+'\t'+r['lemma_id']+'\n').encode());k=(fid,r['word'])
   if off not in weak:
    for h in match.get(k,[]):hits.append((path,off,r['lemma_id'],*h))
   off+=1
 assert H.hexdigest()==sha and n==off
print('WOLD',len({(h[0],h[1]) for h in hits}),[(h[5],h[7],h[-1]) for h in hits][:15],flush=True);(P/'wold-v5-private.json').write_text(json.dumps(hits))
