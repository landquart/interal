import argparse,collections,hashlib,gzip,json,sys
from pathlib import Path
from apply_suffix_batch2 import J,H,req,sha
p=argparse.ArgumentParser()
p.add_argument('audit',type=Path);p.add_argument('rank',type=Path);p.add_argument('initial',type=Path);p.add_argument('output',type=Path)
x=p.parse_args()
a,b,c=[json.loads(path.read_text())['proofs'] for path in (x.initial,x.rank,x.audit)]
assert len(a)==9 and len(b)==3
assert not(set(a)&set(b) or (set(a)|set(b))&set(c))
base=Path('cond-V163-only-open-source-readings.jsonl.gz')
with gzip.open(base,'rt')as f:lines=f.readlines()
assert len(lines)==397 and sha(base)=='c88c7e008b133ffd538a878f4bad1e7a535f3a66cd6cde478e7a7005c2229910'
proof=a|b
sets=(set(),set())
keep=[];prior=[];dist=collections.Counter();done=collections.Counter()
for l in lines:
 r=json.loads(l)
 k=H([r['language'],r['family'],r['reference'],r['source']])
 if k in proof:sets[0].add(k);continue
 prior.append(l)
 if k in c:sets[1].add(k);done[r['language']]+=1;continue
 keep.append(l);dist[r['language']]+=1
assert sets==(set(proof),set(c))
assert len(prior)==385 and hashlib.sha256(''.join(prior).encode()).hexdigest()=='781ec8716f360ecf3811bd4b4ebfcd5fb66602506875b6d5bea11ad945731cc3'
assert len(keep)==385-len(c)
out=''.join(keep).encode()
with x.output.open('xb') as f:
 with gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0)as g:g.write(out)
print(J(dict(conditional_only_initial=397,conditional_only_prior=385,proofs=len(c),resolved=dict(done),remaining=len(keep),remaining_by_language=dict(dist),remaining_jsonl_sha256=hashlib.sha256(out).hexdigest(),remaining_gz_sha256=sha(x.output),main_queue_updated=False)))
