#!/usr/bin/env python3
"""Verify primary revision boundary facts, retaining immutable archived senses."""
import argparse,hashlib,json
from pathlib import Path
p=argparse.ArgumentParser()
for n in ('api-source','frontier','manifest','output'):
    p.add_argument('--'+n,type=Path,required=True)
a=p.parse_args()
def sha(b):return hashlib.sha256(b).hexdigest()
fz=a.frontier.read_bytes()
if sha(fz)!='17adcdebe12107980a2aee65dc5e787b213795d7b1847bdbf67a6005e8e6076b':
    raise ValueError('frozen exact scope input changed')
f=json.loads(fz)
cfg=json.loads(a.manifest.read_text())
raw={}
for file in sorted(a.api_source.glob('*-txt*.json')):
    for page in json.loads(file.read_text())['query']['pages']:
        for rev in page.get('revisions',[]):
            if rev['revid'] in raw:raise ValueError('duplicate revision')
            raw[rev['revid']]=(page['title'],rev,rev['slots']['main']['content'])
out=[]
for case in cfg:
    keys=[[x['family'],x['census_key'],x['source']] for x in f if x['source'][1:3] in case['legacy_ids']]
    if len(keys)!=len(case['legacy_ids']):
        raise ValueError('wrong archive scope count')
    payload=dict(exact_scope_keys=keys,reference=case['reference'],evidence_class=case['evidence_class'],
                 source_finding=case['finding'],external_sources=case['external_sources'],remaining=case['remaining'],
                 canonical_changes=False,counted_resolution=False)
    if 'revisions' in case:
        verified=[]
        for i,rs in enumerate(case['revisions']):
            head,r,source=raw[rs[0]]
            status=any(ln.startswith('# ') or ln.startswith('#{{') for ln in source.splitlines() if case['needle'] in ln)
            if (head,r['revid'],r['timestamp'],sha(source.encode()),status)!=(case['reference'],rs[0],rs[1],rs[2],i!=0):
                raise ValueError('historical source drift')
            if i==1 and r['parentid']!=case['revisions'][0][0]:
                raise ValueError('not an adjacent revision')
            verified.append(dict(id=rs[0],timestamp=rs[1],wikitext_sha256=rs[2],scope_marker_present=status,
                                 url='https://en.wiktionary.org/w/index.php?oldid='+str(rs[0])))
        payload['verified_source_revisions']=verified
    out.append(payload)
a.output.write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n',encoding='utf-8')
