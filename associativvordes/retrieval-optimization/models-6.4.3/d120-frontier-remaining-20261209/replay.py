#!/usr/bin/env python3
"""Refresh the exact archival queue and preserve source-editorial conflicts."""
import argparse,collections,hashlib,json
from pathlib import Path
p=argparse.ArgumentParser()
for n in ('worklist','accepted','summary','german','german-early','english','output'):p.add_argument('--'+n,type=Path,required=True)
a=p.parse_args()
def sha(b):return hashlib.sha256(b).hexdigest()
pins={k:sha(getattr(a,k).read_bytes()) for k in ('worklist','accepted','summary')}
assert pins=={'worklist':'ab5f4b33c30fde46bfa94d7873057c1f2f524f051c3060036e80693c6d1ff225','accepted':'e007536648d769c5cc3504ba727e048dc254dce92cb5b286c59b88beea515be9','summary':'dc2cd6eeb4cd64111b7690d53674b20d4b3e6b2d29dc713b0d4e70e845c92bc3'}
w=json.loads(a.worklist.read_bytes());x=json.loads(a.accepted.read_bytes());r=json.loads(a.summary.read_bytes())
key=[x['family'],x['census_key'],x['source']]
remaining=[q for q in w['records'] if q['scope_key']!=key]
assert len(remaining)==r['residual_scopes']==48
assert dict(collections.Counter(q['language'] for q in remaining))==r['residual_by_language']=={'en':41,'de':7}
assert x['source'][1:3]==[81514,0] and x['attestation_reading']=='figurative_transitive'
def rev(path,i,h,m):
    r,=[r for p in json.loads(path.read_bytes())['query']['pages'].values() for r in p['revisions'] if r['revid']==i]
    b=r['slots']['main']['*']
    assert sha(b.encode())==h and m in b
    return dict(id=i, timestamp=r['timestamp'], content_sha256=h, url=('https://de' if path!=a.english else 'https://en')+'.wiktionary.org/w/index.php?oldid='+str(i))
def scope(id,meaning):
    rr,=[q for q in remaining if q['scope_key'][2][1:3]==[id,meaning]]
    return rr['scope_key']
authority='https://www.inf.fu-berlin.de/lehre/WS16/PsThInf/ausarbeitung/Ausarbeitung_KSS.pdf#page=1'
scopes=[
    {'scope_key':scope(110454,3),'reference':'kontextsensitiv, classification of a formal language',
     'source_versions':[
       rev(a.german_early,952644,'7b8da7a9e62a10c895c01e93a3f98d8631fa436412754e705a5af61b6bd13572','von einer kontextfreien Grammatik ([2b]) erzeugt'),
       rev(a.german,10713588,'ced5a112f9d66ce4eb2864f368a4ba946073d184712aa17f7f1658141e6bae4a','von einer kontextfreien Grammatik ([3]) erzeugt')],
     'primary_references':[authority,'https://john.cs.olemiss.edu/~hcc/csci311/notes/chap11/ch11.pdf#page=8'],
     'finding':'The wording is original editorial source content since observed first 2009 revision, not extraction drift. A context-sensitive language need not be context-free. The language with equal positive counts of a, b and c in order is a standard exact counterexample to the archived necessary condition.',
     'safe_next':'Separate editorial correction, without accepting or replacing this precise archival reading. Other uses are not touched.'},
    {'scope_key':scope(93942,1),'reference':'expositional, purported declared-information usage',
     'source_versions':[
       rev(a.english,738304,'349c4e2d8372a05bc431375cd836aeaadcb705ba7e369918dc696c03517e45f9','[[declare|Declared]] information openly.'),
       rev(a.english,93015992,'f10487fbb39ad179983ac60775891b34695d9b84789481b3c729944506308b6f','[[declare|Declared]] information openly.')],
     'primary_references':[],
     'finding':'The unusual wording is in the first observed 2006 version and is an independent numbered sense there. It is not a lossy serialization of the separate normal adjective. There is no example in either pinned entry.',
     'safe_next':'Do not infer a new sense or reuse common adjective attestations without demonstrating the exact extra component.'}
]
w['records']=remaining
w['counts']=[[lang,route,n] for (lang,route),n in sorted(collections.Counter((q['language'],q['route']) for q in remaining).items())]
w.update(schema='stage643-v181-frontier-d120/1',residual_count=48,cumulative_documented=503,
         d119_removed_exact_scope=key,d119_input_pins=pins,d119_residual_sha256=r['residual_jsonl_sha256'],
         d120_source_editorial_conflicts=scopes,production_changed=False,additional_acceptance=0)
a.output.write_text(json.dumps(w,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n')
