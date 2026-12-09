#!/usr/bin/env python3
"""Replay the exact English anime style scope, separate from a Japanese-origin work."""
import argparse,hashlib,importlib.util,json
from pathlib import Path
p=argparse.ArgumentParser()
for n in ('checkpoint','d112-replay','output'):p.add_argument('--'+n,type=Path,required=True)
a=p.parse_args()
def dig(b):return hashlib.sha256(b).hexdigest()
vpath=a.checkpoint/'validator.py'; prior=a.d112_replay/'cumulative112.jsonl'; proof=a.d112_replay/'d112-proof-extension.jsonl'
assert dig(vpath.read_bytes())=='22ac1db9c2ebf141066733c312ef7a8b9d86ce262790329bc5f3fc6cf9db7384'
assert dig(prior.read_bytes())=='95db67fc01c9c8308005af16caae1bd0c93cb7bc2f6c22188e3e96937db27be6'
assert dig(proof.read_bytes())=='35d495160097a3ce4860deb3f0c55fca38efa0eb4dc970ba3b1266875097a1b0'
sp=importlib.util.spec_from_file_location('v181_validator',vpath)
v=importlib.util.module_from_spec(sp);sp.loader.exec_module(v)
q=a.checkpoint/'remaining.jsonl.gz'; d1=a.checkpoint/'d1.gz'; d2=a.checkpoint/'d2.jsonl'
anchor,=v.load(proof)
assert anchor['source'][1:3]==[9714,0] and anchor['family']=='et11:family:anim'
allq=v.load(q); known={v.indexkey(x) for x in v.load(d1)+[r for r in v.load(d2) if r['research_status']=='documented_model_reference']+v.load(prior)}
case,=[x for x in allq if x['slot']['source'][1:3]==[9714,1] and x['family']==anchor['family']]
k=v.indexkey(case)
assert k not in known and case['slot']['status']=='undecided' and not case['slot']['holds']
assert case['slot']['source'][3]==anchor['source'][3] and case['reference']==anchor['reference'] and case['language']==anchor['language']
assert case['slot']['glosses']==['An artistic style originating in, and associated with, Japanese animation, and that has also been adopted by a comparatively low number of animated works from other countries.']
a.output.mkdir(exist_ok=False)
v.main(q,d1,d2,prior,a.output/'baseline')
before=json.loads((a.output/'baseline/receipt.json').read_bytes())
assert before['cumulative_documentary_scopes']==501 and before['residual_jsonl_sha256']=='3d0fa71d77738533de82f29f0a098b7a3bf456215414aedc60d469091d26323d'
out={x:anchor[x] for x in ('family','reference','language','anchor_membership','anchor_reference','anchor_payload_sha256',
                            'model_reference','documented_first_component','historical_clipping_precedents','evidence_status','canonical_changes')}
out.update(census_key=case['census_key'],source=case['slot']['source'],
    source_urls=['https://www.tandfonline.com/doi/pdf/10.1080/17564905.2025.2610168#page=9',
                 'https://www.merriam-webster.com/dictionary/anime',
                 'https://www.mdpi.com/2076-0752/7/4/59',
                 'https://kotobank.jp/word/%E3%81%82%E3%81%AB%E3%82%81-3206684'],
    route='Exact archival English style only. Yoshimoto printed p.106 distinguishes a style used predominantly in Japan and also elsewhere from the separate Japanese-origin-only and other usages. Merriam-Webster independently gives a style originating in Japan; Santiago Iglesias documents anime-style works outside Japan and distinguishes animesque from general animation. The Japanese clipping source and D112 approved historical-model precedents establish the same ANIM donor chain, not equal frequencies or the adjacent origin-independent English work scope. The cited material establishes a recognized sense, not a numerically measured geographic share.')
def enc(xs):return ''.join(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n' for x in xs).encode()
delta=enc([out]);(a.output/'d113-proof-extension.jsonl').write_bytes(delta)
joined=a.output/'cumulative113.jsonl'; joined.write_bytes(prior.read_bytes()+delta)
v.main(q,d1,d2,joined,a.output/'verified')
after=json.loads((a.output/'verified/receipt.json').read_bytes())
assert after['cumulative_documentary_scopes']==502 and after['residual_by_language']=={'en':42,'de':7}
remainder=[x for x in allq if v.indexkey(x) not in known|{k}]
assert len(remainder)==49 and dig(enc(remainder))==after['residual_jsonl_sha256']
(a.output/'remaining-receipt.json').write_bytes(enc([dict(after,
    linked_existing_models=475,distinct_etymons=27,baseline_receipt=before,
    protected_changes=False,frequency_changed=False,ranking_changed=False)]))
print('Accepted a documentary style scope, excluding the origin-independent scope')
