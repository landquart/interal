"""Verify the frozen scope and registry dependency without modifying a database."""
import gzip, hashlib, json, sys, zipfile
from pathlib import Path

def sha(b):
    return hashlib.sha256(b).hexdigest()

def need(value, message):
    if not value:
        raise ValueError(message)

def key(row):
    return row[0], row[1], tuple(row[2])

archive, worklist, authority, scan = map(Path, sys.argv[1:5])
pins = dict(archive='85f9bfb4a0e7180c2e6cfd1daf3b543bf8326b39923f526ed79e30e7c0c649e7',
            worklist='37d66ace0dd6db65786de63ae1b1e19b7155222afddc5751b5a67cda117e5426',
            authority='5672f9ec2f27969ba6a2b22a9184f12d6ff91c51edff7d101587e06f1b89bb50',
            scan='edec86903e6f85755dce31a68a867db0c7f546f09f0ee7f6b652465117d77eb0')
for name, path in dict(archive=archive,worklist=worklist,authority=authority,scan=scan).items():
    need(sha(path.read_bytes())==pins[name], f'{name} hash mismatch')
with zipfile.ZipFile(archive) as z:
    packed = z.read('v181/remaining.jsonl.gz')
queue_sha = 'b6ed6ea3ababfe366abef6a1e14aab7e399151af0972e683d98bd8e00ce380ae'
need(sha(packed) == queue_sha, 'queue mismatch')
rows=[json.loads(line) for line in gzip.decompress(packed).splitlines()]
idx={key([r['family'],r['census_key'],r['slot']['source']]):r for r in rows}
need(len(rows)==len(idx)==551, 'nonunique or incomplete queue')
route=json.loads(worklist.read_bytes())['records']
auth=json.loads(authority.read_bytes())
candidate = [x for x in route if x['scope_key'][2][1:3]==[262802,0]]
need(len(candidate)==1, 'ambiguous scope')
item,=candidate
k=key(item['scope_key'])
r=idx[k]
need(r['reference']=='coactive\tadj' and r['language']=='en', 'lemma/part-of-speech mismatch')
need(r['slot']['glosses']==['Serving to compel or constrain; compulsory; restrictive.'], 'gloss mismatch')
need(item['route']=='formation_draft_not_admitted' and not item['counts_as_resolved'],'scope is not an open formation draft')
dep=[a['dependency_batch'] for a in auth if k in set(map(key,a['exact_keys']))]
need(len(dep)==1, 'missing or duplicated registry dependency')
out={'schema':'stage643-d139-coactive-scope/1','pins':pins,'queue_sha256':queue_sha,
     'scope_key':item['scope_key'],'registry_dependency':dep[0],
     'headword':'coactive','pos':'adj','language':'en','page':546,'column':3,'scan_leaf':562,
     'new_documentary_loci':1,'accepted_scopes':0,'registry_updates':0,'typed_ipm_updates':0}
Path(sys.argv[5]).write_text(json.dumps(out,indent=2,sort_keys=True)+'\n')
