#!/usr/bin/env python3
"""Replay exact current worklist and context bounds; preserve base evidence."""
import argparse,collections,hashlib,json,gzip
from pathlib import Path
p=argparse.ArgumentParser()
for n in ('checkpoint','frontier','routing','v181-receipt','accepted','clipping','stade','subtitles','precognition','output'):
    p.add_argument('--'+n,type=Path,required=True)
a=p.parse_args()
pins={'checkpoint':'b6ed6ea3ababfe366abef6a1e14aab7e399151af0972e683d98bd8e00ce380ae',
 'frontier':'c5c4e17a2a027af5b109b8fa29c7307510ad544ebe3dae8e81de4efac5d71d8e',
 'routing':'8c603817fef0fe8ea6983a67a0a6b711e3f8fa6ce1f4b96f3b6ca8460f8980bc',
 'v181_receipt':'edffda9b6b8cbc0bee1a7e18d2796b65d5969acce5bd1edb69f5092103102a75',
 'accepted':'5d739361239ba9da433bda45a897589c39e7aaa5dce652fa1b3d256b09ec195e',
 'clipping':'d72b777f66a61d1121398e8761bc1ab6d79b67b250ce515a8518893ffa223b49',
 'stade':'0279bad30bc2b423f69485cf7c35cc7cf603b0574772452627518c568bcf23d1',
 'subtitles':'3de51cd72a56a9d7b048b87d12759d46a00b42e03f962cacce3adc911f2888cf',
 'precognition':'88deb0c21c59576408faa659b560d68c60de0d02bac8b6c3e5ecb26f9cac90ef'}
def can(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def dig(b):return hashlib.sha256(b).hexdigest()
raw={}
for k,h in pins.items():
    raw[k]=getattr(a,k).read_bytes()
    if dig(raw[k])!=h:raise ValueError(k)
def j(k):return json.loads(raw[k])
def archive(x):return [x['family'],x['census_key'],x['source'] if 'source' in x else x['slot']['source']]
full=[json.loads(line) for line in gzip.decompress(raw['checkpoint']).splitlines()]
prior=j('routing')['records'];front=json.loads(gzip.decompress(raw['frontier']))
assert len({can(archive(x)) for x in full})==len(full)==551
active={can(archive(r)) for r in front};expected=can(archive(j('accepted')))
assert len(active)==len(prior)==52 and len({can(x['scope_key']) for x in prior})==52
assert {can(x['scope_key']) for x in prior}==active and expected in active
remaining_old=[x for x in full if can(archive(x)) in active]
remaining=[x for x in remaining_old if can(archive(x))!=expected]
linefmt=lambda rows:(''.join(can(x)+'\n' for x in rows)).encode()
report=j('v181_receipt')
assert len(remaining)==report['residual_scopes']==51 and report['cumulative_documentary_scopes']==500
assert dig(linefmt(remaining_old))==report['baseline_receipt']['residual_jsonl_sha256']
assert dig(linefmt(remaining))==report['residual_jsonl_sha256']
assert dict(collections.Counter(x['language'] for x in remaining))==report['residual_by_language']
assert all(not x['slot']['holds'] and x['slot']['status']=='undecided' for x in remaining_old)
open_keys=active-{expected}
clip={can(r['exact_key']):r for r in j('clipping')['records']}
bnc=j('stade'); assert not bnc['strict_extra_rank_transition']
stb={can(r['exact_key']):r for r in bnc['senses']};assert len(stb)==6
assert list(sorted(v['BNC_upper_tokens'] for v in stb.values()))==[5,5,5,5,5,10]
sub=j('subtitles')['records']; st={}
for head,r in sub.items():
    for k in r['exact_scope_candidates']:
        u=can(k)
        assert u not in st and not r['frequency_transferred']
        st[u]=(head,r)
assert set(st)&{expected}=={expected} and len(st)==3
pr=j('precognition'); assert not pr['strict_dominance_proved']
pkeys={can(k):r for k,r in zip(pr['exact_keys'],[pr['bounds']['psychic'],pr['bounds']['legal']],strict=True)}
assert all(k[2][1:3]==[151924,n] for n,k in enumerate(pr['exact_keys']))
assert set(clip)|set(stb)|set(pkeys)<=open_keys and set(stb).isdisjoint(st) and not set(clip)&(set(stb)|set(st)|set(pkeys))
counts=collections.Counter()
rows=[]
for r in prior:
    key=can(r['scope_key'])
    if key==expected:continue
    row=dict(r,frequency_hints={},uncounted_conditional_model_candidate=None)
    if key in clip:
        v=clip[key]
        row['uncounted_conditional_model_candidate']=v['model']
        row['next_action']='require_confirmed_clipping_rule_no_origin_repeat'
    if key in stb:
        v=stb[key]
        row['frequency_hints']['BNC']={'IPM':v['BNC_IPM'],'group':'stade-coastal' if r['scope_key'][2][1]==126073 else 'stade-noncoastal','F_outer':v['conditional_F']}
    if key in pkeys:
        v=pkeys[key]
        row['frequency_hints']['BNC']={'IPM':v['IPM'],'group':'precognition-shared','F_outer':v['F_conditional']}
    if key in st:
        head,v=st[key]
        row['frequency_hints']['DE-2018-subtitles']={'IPM':v['SPACY_2018_IPM'],'group':'praeposition-shared','F_outer_with_DLEX':v['F_conditional']}
    counts[(row['language'],row['route'])]+=1
    rows.append(row)
assert len(rows)==len(open_keys)==51 and all(not x['counts_as_resolved'] and not x['canonical_model_bound_here'] for x in rows)
assert sum(v for (_,k),v in counts.items() if k=='formation_draft_not_admitted')==22
assert not any(k=='model_registry' for _,k in counts)
out={'schema':'stage643-national-current-noncanonical-51/1','pins':pins,'records':rows,
 'cumulative_documented':500,'residual_count':51,'draft_only_scopes':22,'distinct_clip_scenarios':2,
 'physical_scope_joins_only':True,'registry_gap_routing_now_reclassified_not_accepted':True,
 'separate_V182_keyset_unavailable':True,'index_projection_locked':True,'numeric_transfer':False,
 'counts':[list(k)+[v] for k,v in sorted(counts.items())],
 'shared_group_constraints':{'stade_noncoastal_sum_at_most':5,'stade_coastal_plus_noncoastal_at_most':10,
  'precognition_sum_at_most':16,'praeposition_subtitles_sum_at_most':25},
 'documented_Datei_rank_not_certified':{'key':json.loads(expected),'F_outer':st[expected][1]['F_conditional']}}
a.output.write_bytes((can(out)+'\n').encode())
