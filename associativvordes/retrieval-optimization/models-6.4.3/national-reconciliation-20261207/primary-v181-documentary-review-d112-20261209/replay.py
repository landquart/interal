#!/usr/bin/env python3
"""Verify clipped-donor precedents and extend only exact documentary references."""
import argparse,hashlib,importlib.util,json,sqlite3
from pathlib import Path
p=argparse.ArgumentParser()
for n in ('checkpoint','scenario','registry','output'):p.add_argument('--'+n,type=Path,required=True)
a=p.parse_args()
def dig(b):return hashlib.sha256(b).hexdigest()
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
pinned={'scenario':'d72b777f66a61d1121398e8761bc1ab6d79b67b250ce515a8518893ffa223b49',
 'registry':'a04bd1575730bebcbf0519b10e94eb10636cf00a833d22f9726ed16ca3b0a8ad'}
for k,h in pinned.items():
    if sha(getattr(a,k))!=h:raise ValueError(k)
base=a.checkpoint/'replay-a/cumulative107.jsonl'; vpath=a.checkpoint/'validator.py'
assert sha(base)=='507e91622729c7aff5544fdaa4ddbf71a5eee704ee5b14c04a35e72d7fa68080'
assert sha(vpath)=='22ac1db9c2ebf141066733c312ef7a8b9d86ce262790329bc5f3fc6cf9db7384'
spec=importlib.util.spec_from_file_location('v181_validator',vpath)
v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
reg=sqlite3.connect(a.registry.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def reg_row(i):
    payload,=reg.execute('select payload from membership where id=?',(i,)).fetchone()
    return json.loads(payload),dig(payload.encode())
precedent={}
for i,word,formative,d in [
 ('et11:membership:730','mob','mobilis_adjective_from_movere','959da255cafc923003cde74001a3708bb19b862b79271b986101ea205badbba0'),
 ('et11:membership:5822','Labor','laboratorium_place_noun_from_laborare','c6ec763864613f655e66deb720baee5f31d64024b17b6fd5cd131b7207876b64'),
 ('et11:membership:1212','Fakt','factum_nominalization','23af62716aefb11dde5951f4f640d4ce37b4b1aa61ee026c3c68cb51b95662af')]:
    r,h=reg_row(i)
    assert h==d and r['word']==word and r['documented_first_component']==formative
    assert r['authority']=='exact_confirmed_archive_scope'
    precedent[i]={'word':word,'first_component':formative,'model':r['documented_model'],'payload_sha256':h}
q=a.checkpoint/'remaining.jsonl.gz'; d1=a.checkpoint/'d1.gz'; d2=a.checkpoint/'d2.jsonl'
allslots={v.indexkey(x):x for x in v.load(q)}
known={v.indexkey(x) for x in v.load(d1)+[r for r in v.load(d2) if r['research_status']=='documented_model_reference']+v.load(base)}
a.output.mkdir(exist_ok=False)
v.main(q,d1,d2,base,a.output/'baseline')
before=json.loads((a.output/'baseline/receipt.json').read_bytes())
assert before['cumulative_documentary_scopes']==500 and before['residual_jsonl_sha256']=='97496abff6b65c6273051986d0349c682cd105c56555cf2ec4b46409a1c5e4dd'
review=json.loads(a.scenario.read_bytes())['records']
narrow_proofs={}
narrow_proofs[(9714,0)]=('Exact Japanese-origin animated work only. Japanese Digital Daijisen explicitly gives both the clipping of animēshon and this English borrowing. Merriam-Webster history independently records the return loan (its modern style definition alone is not the scope proof). Yoshimoto’s early Japanese attestations tie the shortened word directly to the animation medium and works. The ANIM segment and both consonants survive. Exact registry cases mob and Labor retain their historical model after the first formative is entirely absent on the surface; neither this precedent nor Datei requires a visible productive English -ation. The cited process anchor supplies the original first formative, not a frequency or identical meaning. The style and general-origin records are not included.')
new=[]
for x in review:
    k=(x['exact_key'][0],x['exact_key'][1],tuple(x['exact_key'][2]))
    ids=k[2][1:3]
    if ids not in narrow_proofs:continue
    s=allslots[k]
    assert k not in known and s['slot']['status']=='undecided' and not s['slot']['holds']
    assert s['slot']['glosses']==x['exact_archived_glosses']
    target,th=reg_row(x['anchor_id'])
    assert th==x['existing_anchor_payload_sha256']
    assert (target['documented_model'],target['documented_first_component'],target['word'])==(x['model'],x['historical_first'],x['anchor_word'])
    r={n:s[n] for n in ('family','census_key','reference','language')}
    r.update(source=s['slot']['source'],canonical_changes=False,evidence_status='documentary_formation_only',
             anchor_membership=x['anchor_id'],anchor_reference=x['anchor_word'],anchor_payload_sha256=th,
             model_reference=x['model'],documented_first_component=x['historical_first'],
             historical_clipping_precedents=precedent,
             source_urls=x['sources'],route=narrow_proofs[ids])
    new.append(r)
assert len(new)==len(narrow_proofs)
reg.close()
def enc(xs):return ''.join(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n' for x in xs).encode()
delta=enc(new);(a.output/'d112-proof-extension.jsonl').write_bytes(delta)
joined=a.output/'cumulative112.jsonl';joined.write_bytes(base.read_bytes()+delta)
v.main(q,d1,d2,joined,a.output/'verified')
after=json.loads((a.output/'verified/receipt.json').read_bytes())
assert after['cumulative_documentary_scopes']==500+len(new) and after['residual_by_language']=={'en':44-len(new),'de':7}
remainder=[x for x in v.load(q) if v.indexkey(x) not in known|{v.indexkey(x) for x in new}]
assert len(remainder)==51-len(new) and dig(enc(remainder))==after['residual_jsonl_sha256']
(a.output/'remaining-receipt.json').write_bytes(enc([dict(after,
    linked_existing_models=473+len(new),distinct_etymons=27,
    baseline_receipt=before,protected_changes=False,frequency_changed=False,ranking_changed=False)]))
print('Accepted only explicitly identified documentary existing-model scopes',len(new))
