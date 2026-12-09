#!/usr/bin/env python3
"""Materialize the exact D113 remainder without carrying obsolete holds."""
import argparse,collections,hashlib,gzip,json
from pathlib import Path
p=argparse.ArgumentParser()
for n in ('checkpoint','old-report','d112-proof','d113-proof','new-receipt','output'):
    p.add_argument('--'+n,type=Path,required=True)
a=p.parse_args()
pins={'checkpoint':'b6ed6ea3ababfe366abef6a1e14aab7e399151af0972e683d98bd8e00ce380ae',
 'old_report':'49de264fafb115f2beb42531f2e4e884cea1c0f495fb3a2d7b2156bce62976be',
 'd112_proof':'35d495160097a3ce4860deb3f0c55fca38efa0eb4dc970ba3b1266875097a1b0',
 'd113_proof':'0be7fde4edc7654202cabe51688bd1957b60f40d8d0aee54bab9c6536f852b9d',
 'new_receipt':'73e51e1bca582261964a075f5d0c9c21a36f8b4ee9fc4cd268b278c5ca61bee0'}
def h(b):return hashlib.sha256(b).hexdigest()
raw={}
for k,v in pins.items():
    raw[k]=getattr(a,k).read_bytes()
    if h(raw[k])!=v:raise ValueError(k)
def j(k):return json.loads(raw[k])
def can(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def k(x):return can([x['family'],x['census_key'],x['source'] if 'source' in x else x['slot']['source']])
q=[json.loads(line) for line in gzip.decompress(raw['checkpoint']).splitlines()]
old=j('old_report'); pins_out=j('new_receipt')
closed=[j(x) for x in ('d112_proof','d113_proof')]
assert [x['source'][1:3] for x in closed]==[[9714,0],[9714,1]]
assert all(not x['canonical_changes'] and x['anchor_membership']=='et11:membership:1780' for x in closed)
active={can(r['scope_key']):r for r in old['records']}
assert old['cumulative_documented']==500 and len(active)==len(old['records'])==51
for z in closed:
    del active[k(z)]
nq=[r for r in q if k(r) in active]
assert len(nq)==len(active)==49 and h(''.join(can(r)+'\n' for r in nq).encode())==pins_out['residual_jsonl_sha256']
cnt=collections.Counter()
for r in active.values():
    cnt[r['language'],r['route']]+=1
assert dict(collections.Counter(r['language'] for r in active.values()))==pins_out['residual_by_language']
assert not any(r['counts_as_resolved'] or r['canonical_model_bound_here'] for r in active.values())
assert sum(r['route']=='formation_draft_not_admitted' for r in active.values())==22
assert sum(bool(r['uncounted_conditional_model_candidate']) for r in active.values())==1
res=dict(old)
res.update(schema='stage643-national-current-noncanonical-49/1',latest_increment_pins=pins,
    cumulative_documented=502,residual_count=49,distinct_clip_scenarios=1,
    counts=[list(k)+[v] for k,v in sorted(cnt.items())],
    records=[active[x] for x in sorted(active)],d112_d113_documentary_keys=[json.loads(k(x)) for x in closed])
# All frequency constraints must persist verbatim, separate from classification.
assert res['shared_group_constraints']==old['shared_group_constraints'] and not res['numeric_transfer']
a.output.write_bytes((can(res)+'\n').encode())
