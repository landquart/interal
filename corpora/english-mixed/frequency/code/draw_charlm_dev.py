#!/usr/bin/env python3
"""Independent in-domain development stress slice for targeted CharLM: lexical ambiguity, contractions, medial capitalized names.
Not a population-accuracy estimate. Never reads the Stage7 fold."""
import argparse,collections,heapq,json,re,hashlib
from pathlib import Path
import stage1_build as base
from draw_pilot import key as dig
MASK={'homograph':re.compile(r"\b(?:lead|leads|record|records|right|left|saw|leaves|read|found|means|like|back|close|live|refuse|content|round|rose|set|well)\b",re.I),
      'medial_caps':re.compile(r"(?<=[a-z] )[A-Z][a-z]{2,18}\b"),
      'contraction':re.compile(r"\b[A-Za-z]{1,14}(?:n['’]t|['’](?:s|d|ve|m|re|ll))\b",re.I)}
def pick(indir,pilot_dir,out):
    old={x['document_sha256'] for p in pilot_dir.glob('pilot-*.json') for x in json.loads(p.read_text())}
    m=json.loads((indir/'clean-manifest.json').read_text());h=collections.defaultdict(list);k=5
    for f in m['blocks']:
        for d in base.zlines(indir/f['filename']):
            if dig('en-mixed-2026-holdout',d['id'])%5!=2 or d['original_text_sha256'] in old or d['words']<25:continue
            u=d['text'];i=d['id'];g=d['genre']
            for cat,rx in MASK.items():
                pr=-dig('en-stage5-targeted-dev:'+cat,i)
                hp=h[(cat,g)]
                if len(hp)>=k and pr<=hp[0][0]:continue
                choices=list(rx.finditer(u));n=len(choices)
                if not n:continue
                r=choices[dig('en-dev-target:'+cat,i)%n];a=r.start();z=r.end()
                a0=max(0,a-120);z0=min(len(u),z+120)
                while a0 and u[a0-1].isalnum():a0-=1
                while z0<len(u) and u[z0].isalnum():z0+=1
                row={'genre':g,'text':u[a0:z0],'relative_target':[a-a0,z-a0],'source':d['source'],'stress':cat,'surface':u[a:z]}
                if len(hp)<k:heapq.heappush(hp,(pr,i,row))
                else:heapq.heapreplace(hp,(pr,i,row))
    q=[[],[],[]]; ct=collections.Counter()
    for (cat,g),v in sorted(h.items()):
        for _,id,row in sorted(v):
            ct[cat]+=1;row['case']=cat+'-'+str(ct[cat]).zfill(3)
            q[(sum(ct.values())-1)%3].append(row)
    out.mkdir(exist_ok=True,parents=True)
    s=[]
    for j,d in enumerate(q,1):
        p=out/f'dev-{j}.json';base.put_json(p,d);s.append([p.name,base.strong(p),len(d)])
    base.put_json(out/'selection-lock.json',{'sources':'stage2 disjoint fold 2 (production independent gate reserved fold 1), excludes generic pilot IDs','corpus_manifest_sha256':base.strong(indir/'clean-manifest.json'),'rules_predeclared':list(MASK),'packets':s,'eligible_positions':dict(ct),'selection_is_not_prevalence_weighted':True})
    print(base.dump({'positions':dict(ct),'packets':s}))
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('stage2',type=Path);a.add_argument('pilot',type=Path);a.add_argument('out',type=Path);x=a.parse_args();pick(x.stage2,x.pilot,x.out)
