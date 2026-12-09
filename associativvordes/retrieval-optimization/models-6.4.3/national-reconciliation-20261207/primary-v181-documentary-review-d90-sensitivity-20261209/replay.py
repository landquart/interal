#!/usr/bin/env python3
"""Compute a read-only, non-registering sensitivity scenario for documented ST scopes."""
import argparse,concurrent.futures,hashlib,json,sys
from pathlib import Path
p=argparse.ArgumentParser()
for n in ('checkpoint','code','source-lock','source-root','registry','output'):p.add_argument('--'+n,type=Path,required=True)
a=p.parse_args()
def sha(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
locks={'d88.json':'0c32739ad90d131b509d44b4eb80d2382656b063a3a49a97926db8621ae81a63',
       'd89.json':'43171a91a9d9719e551b33538269aaecf9f07a6095d595591781dd193cd4426f',
       'registry':'a04bd1575730bebcbf0519b10e94eb10636cf00a833d22f9726ed16ca3b0a8ad',
       'source-lock':'d1a0777c5318b35992b60413cf43de203e3f1b7b709b1f3d5e7c5ca769cdee79',
       'automatic_frequency.py':'f9c6fef4d829a31c4f2eaae012210fe4844d8ca78d8f8e3a8b744926f2aaee22',
       'replay_raw_ipm_sources.py':'00537f4c5600369067370bf075cc745545150f7cd8316d181283bedb5e58a1f7',
       'model_frequency_proof_gate.py':'07a1bce8dd777ef335e8d1687b786d6168937eec14621991435d15cea0652cca'}
def path(n):
    if n=='registry':return a.registry
    if n=='source-lock':return a.source_lock
    return (a.code if n.endswith('.py') else a.checkpoint)/n
for name,h in locks.items():
    if sha(path(name))!=h:raise ValueError(f'input drift: {name}')
sys.path.insert(0,str(a.code.resolve()))
sys.dont_write_bytecode=True
from automatic_frequency import load_lock,observation,recalc,scan,p_bounds,dbread,top_five_bounds,canon
from replay_raw_ipm_sources import broad,norm
from model_frequency_proof_gate import select
def load(n):return json.loads(path(n).read_text())
d88,=[x for x in load('d88.json') if x['dependency']=='en_st_stabulum']
d89,=[x for x in load('d89.json') if x['scope']['source'][1:3]==[44482,0]]
def key(x):return [x['family'],x['census_key'],x['source']]
if len(d88['scopes'])!=8 or str(d89['attestation'])!='independent_exact_verbal_ing_form':
    raise ValueError('incomplete prior ST documentary packet')
equine,=[x for x in d88['scopes'] if x['source'][1:3]==[44482,0]]
if key(equine)!=key(d89['scope']) or d88['model_reference'] or d89['model_reference']:
    raise ValueError('unexpected model or reading')
words={x['reference'].split('\t')[0] for x in d88['scopes']}
wanted=set(map(broad,words))
src={k:v for k,v in load_lock(a.source_lock,locks['source-lock']).items() if v['language']=='en'}
if len(src)!=4:raise ValueError('unexpected English source count')
def read(item):
    sid,s=item
    rows,state=scan(s,a.source_root/sid,wanted,broad,None,None,False)
    if state!='verified_scan':raise ValueError('unverified source')
    return sid,{w:observation(s,w,sorted(rows.get(broad(w),[])),True,norm) for w in words}
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
    obs=dict(pool.map(read,sorted(src.items())))
profiles={}
for w in sorted(words):
    sources={k:obs[k][w] for k in sorted(src)}
    F,cats=recalc(src,{k:v['IPM'] for k,v in sources.items()})
    if F[0]!=0:raise ValueError('spelling must not manufacture floor')
    profiles[w]={'F_spelling_ceiling_only':F,'sources':sources,'category_intervals':cats}
registry=[]
with dbread(a.registry) as c:
    for m,raw in c.execute("SELECT id,payload FROM model WHERE family='et11:family:st' AND language='en' ORDER BY id"):
        model=json.loads(raw)
        digest=hashlib.sha256(raw.encode()).hexdigest()
        if d88['existing_registry_hashes'].get(m)!=digest:raise ValueError('model inventory drift')
        registry.append({'model':m,'payload_sha256':digest,'candidate_count':len(model['candidates']),
                         'working_representative':model['working_representative'],
                         'P_no_A_or_inventory':[0,100]})
    stable=c.execute("SELECT id,F_lower,F_upper FROM ipm_lexeme WHERE language='en' AND word='stable'").fetchall()
if len(registry)!=8 or len(stable)!=1:raise ValueError('wrong registry snapshot')
scenario='exploratory stabulum pool; not a model ID'
proof=[]
for x in d88['scopes']:
    w=x['reference'].split('\t')[0]
    proof.append(dict(scope=canon(key(x)),lexeme=None,F=profiles[w]['F_spelling_ceiling_only'],model=scenario,
                 first_component_proven=False,confirmed_membership=False,exact_lexeme_frequency=False,excluded=False))
same=select(scenario,proof,False)
if same['representative_lexeme'] is not None or len(same['open_competitors'])!=8:
    raise ValueError('illegal representative or wrong reading count')
F=[0,max(r['F'][1] for r in proof)]
P=p_bounds(F,[0,100])
# Whole-model F/P is unbounded within [0,100] until the inventory is confirmed.
# This intentionally over-approximates scores; no missing-A confidence is manufactured.
bound=top_five_bounds({**{x['model']:x['P_no_A_or_inventory'] for x in registry},scenario:[0,100]})[scenario]
if not bound['possible_top5'] or bound['certain_in_finite_top5']:
    raise ValueError('unexpected top-five conclusion')
a.output.mkdir()
def emit(n,data):(a.output/n).write_text(canon(data)+'\n',encoding='utf8')
emit('sensitivity.json',dict(profiles=profiles,exact_scopes=[key(x) for x in d88['scopes']],
    verified_sources={k:v['sha256'] for k,v in sorted(src.items())},input_model_registry=registry,
    existing_stable_spelling_frequency_not_transferred=stable,notes=[
    'Seven lemmas are queried for eight separate reading keys. The two stablemate keys share a spelling ceiling, not a counted lexical or sense frequency.',
    'All candidate intervals are upper bounds for spellings only. No confirmed representative can be selected.',
    'No A input and no complete candidate inventory. Closed-eight bound is illustrative only; do not extend it to the full model or use it to eliminate an eligible lexeme.'
    ],exact_pool_F=F,exact_pool_P_if_A_unknown=P,incomplete_inventory_model_P=[0,100],
    top_five_outer_bound=bound,proof=same,canonically_applied=False))
emit('receipt.json',dict(schema='interal-v181-d90-frequency-sensitivity/1',input_locks=locks,
    calculation_sha256=sha(a.output/'sensitivity.json'),documented=499,remaining=52,new_bindings=0,
    lexical_floors_added=0,working_representatives_added=0,models_added=0,strict_prunes=0))
