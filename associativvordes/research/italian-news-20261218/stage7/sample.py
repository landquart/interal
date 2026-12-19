import json,csv,hashlib,random,zstandard as z,collections
from pathlib import Path
def rows(p):
 with z.open('../it45/'+p+'.jsonl.zst','rt') as f:
  for line in f: yield json.loads(line)
def table(p):return csv.DictReader(open('../'+p+'.tsv'),delimiter='\t')
if __name__=='__main__':
 sel={(r['lemma'],r['upos']):int(r['total_count']) for r in table('stage6/italian')}
 ok={(l,t,w):k for l,t,w,a,b,c,s,r,k in rows('output/decisions') if s=='ok' and (k,t) in sel}
 edit={(i,a):[new] for p in ['patch','plural'] for i,a,b,old,new in rows(p)}
 seen=set();counts=collections.Counter();rng=random.Random(741906)
 samples=collections.defaultdict(list)
 excluded={json.loads(x)[0] for x in open('../bench/data/domain.jsonl')}
 for n,h in json.load(open('../fast3/verified.json')):
  data=Path(f'../fast3/parts/{n:05}.zst').read_bytes()
  assert hashlib.sha256(data).hexdigest()==h
  lines=z.ZstdDecompressor().decompress(data).splitlines()
  for line in lines:
   i=line[2:line.index(b'"',2)].decode()
   assert i not in seen
   seen.add(i);counts[i[0]]+=1
  for line in rng.sample(lines,min(3,len(lines))):
   i,doc=json.loads(line)
   if i in excluded:continue
   sent=rng.choice(doc)
   seq=[(a,w,l,t) for a,b,ws in sent for w,l,t,*_ in edit.get((i,a),ws)]
   pool=[(j,a,w,ok[l,t,w],t) for j,(a,w,l,t) in enumerate(seq) if (l,t,w) in ok]
   if pool:
    j,a,w,l,t=rng.choice(pool)
    ctx=' '.join(('['+v+']' if k==j else v) for k,(_,v,*_) in enumerate(seq) if abs(k-j)<=4)
    samples[i[0]].append((i,a,j,ctx,w,l,t))
 for line in open('../result/corpus.jsonl'):
  seen.remove(json.loads(line)['id'])
 assert not seen
 print(counts)
 with open('test.tsv','w') as f:
  out=csv.writer(f,delimiter='\t')
  for s in 'LIF':
   for row in rng.sample(samples[s],60):out.writerow(row)
