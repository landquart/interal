#!/usr/bin/env python3
"""Read-only batch spelling ceilings for exact remaining V181 scope keys."""
import argparse, concurrent.futures, hashlib, json, sys
from pathlib import Path
p=argparse.ArgumentParser()
for k in ('frontier','code','source-lock','source-root','output'):
    p.add_argument('--'+k,type=Path,required=True)
a=p.parse_args()
sys.dont_write_bytecode=True
sys.path.insert(0,str(a.code.resolve()))
from automatic_frequency import canon, digest, load_lock, observation, recalc, scan
from replay_raw_ipm_sources import broad, norm
frontier_hash='17adcdebe12107980a2aee65dc5e787b213795d7b1847bdbf67a6005e8e6076b'
lock_hash='d1a0777c5318b35992b60413cf43de203e3f1b7b709b1f3d5e7c5ca769cdee79'
engine={'automatic_frequency.py':'f9c6fef4d829a31c4f2eaae012210fe4844d8ca78d8f8e3a8b744926f2aaee22',
        'replay_raw_ipm_sources.py':'00537f4c5600369067370bf075cc745545150f7cd8316d181283bedb5e58a1f7'}
if digest(a.frontier)!=frontier_hash or any(digest(a.code/k)!=v for k,v in engine.items()):
    raise ValueError('input drift')
authorized={'en':{262802,527868,9714,151924,81514,44349,24378,485358,56514,133145,551377,161824,93942,31013,105162,126069,126071,126072,126073,88286,519863,11264},
            'de':{70832,578819,9402983,110454}}
rows=[r for r in json.loads(a.frontier.read_bytes()) if r['source'][1] in authorized.get(r['language'],set())]
def scope(r):return r['family'],r['census_key'],tuple(r['source'])
if len({scope(r) for r in rows})!=len(rows): raise ValueError('duplicate archived key')
src={k:v for k,v in load_lock(a.source_lock,lock_hash).items() if v['language'] in authorized}
if len(src)!=8:raise ValueError('expected four source lists in each language')
def words(lang):return {r['reference'].split('\t')[0] for r in rows if r['language']==lang}
def source(pair):
    sid,s=pair; w=words(s['language'])
    b,state=scan(s,a.source_root/sid,set(map(broad,w)),broad,None,None,False)
    if state!='verified_scan':raise ValueError(sid+': '+state)
    return sid,{x:observation(s,x,sorted(b.get(broad(x),[])),True,norm) for x in w}
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
    obs=dict(pool.map(source,sorted(src.items())))
profiles={}
for lang in sorted(authorized):
    sl={k:v for k,v in src.items() if v['language']==lang}
    profiles[lang]={}
    for w in sorted(words(lang)):
        o={k:obs[k][w] for k in sorted(sl)}
        F,cats=recalc(sl,{k:v['IPM'] for k,v in o.items()})
        if F[0]!=0:raise ValueError('unsafe manufacture of lower bound')
        profiles[lang][w]=dict(F=F,spelling_only=True,sources=o,category_intervals=cats,
           scoped_keys=[scope(r) for r in rows if r['language']==lang and r['reference'].split('\t')[0]==w])
data=dict(schema='interal-v181-remaining-spelling-ceilings/1', frontier_sha256=frontier_hash,
   engine_source_sha256=engine,source_lock_sha256=lock_hash,
   verified_sources={k:v['sha256'] for k,v in src.items()},profile_count=sum(map(len,profiles.values())),
   scope_count=len(rows),profiles=profiles,canonical_changes=False,counted_resolution=False)
a.output.write_text(canon(data)+'\n',encoding='utf-8')
for lang,d in profiles.items():
    for w,q in sorted(d.items(),key=lambda z:z[1]['F'][1]):
        print(lang,w,q['F'][1],len(q['scoped_keys']))
