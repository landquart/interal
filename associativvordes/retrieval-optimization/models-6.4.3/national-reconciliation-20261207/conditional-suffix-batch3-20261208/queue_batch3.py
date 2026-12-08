import argparse,collections,hashlib,gzip,json
from pathlib import Path
from apply_batch3 import J,H,req,sha
p=argparse.ArgumentParser()
p.add_argument('audit',type=Path);p.add_argument('old1',type=Path);p.add_argument('old2',type=Path);p.add_argument('old3',type=Path);p.add_argument('output',type=Path)
p.add_argument('--archived-audit',type=Path)
x=p.parse_args()
a,b,c,d=[json.loads(path.read_text())['proofs'] for path in (x.old1,x.old2,x.old3,x.audit)]
assert (len(a),len(b),len(c))==(9,3,7)
if x.archived_audit:
 extra=json.loads(x.archived_audit.read_text())
 assert len(extra['proofs'])==1 and extra['changed_rank_models']==1
 assert extra['baseline_sha256']==json.loads(x.audit.read_text())['output_sha256']
 assert not (set(extra['proofs'])&set(d))
 d=d|extra['proofs']
assert len(a|b|c|d)==19+len(d)
base=Path('cond-V163-only-open-source-readings.jsonl.gz')
with gzip.open(base,'rt')as f:lines=f.readlines()
assert len(lines)==397 and sha(base)=='c88c7e008b133ffd538a878f4bad1e7a535f3a66cd6cde478e7a7005c2229910'
proof=a|b|c
sets=(set(),set())
keep=[];prior=[];dist=collections.Counter();done=collections.Counter()
for l in lines:
 r=json.loads(l)
 k=H([r['language'],r['family'],r['reference'],r['source']])
 if k in proof:sets[0].add(k);continue
 prior.append(l)
 if k in d:sets[1].add(k);done[r['language']]+=1;continue
 keep.append(l);dist[r['language']]+=1
assert sets==(set(proof),set(d))
assert len(prior)==378 and hashlib.sha256(''.join(prior).encode()).hexdigest()=='555fd5fc12e9eaa0969a18a1ffe0f51d1f692fd18c0b5a9d1c901ee0181c6e39'
assert len(keep)==378-len(d)
out=''.join(keep).encode()
with x.output.open('xb') as f:
 with gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0)as g:g.write(out)
print(J(dict(conditional_only_initial=397,conditional_only_prior=378,proofs=len(d),resolved=dict(done),remaining=len(keep),remaining_by_language=dict(dist),remaining_jsonl_sha256=hashlib.sha256(out).hexdigest(),remaining_gz_sha256=sha(x.output),main_queue_updated=False)))
