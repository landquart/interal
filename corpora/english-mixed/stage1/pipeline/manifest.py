#!/usr/bin/env python3
"""Build a content-locked input manifest from *reviewed* source-specific admission rules.
Refuses unknown producers, genres and licenses; no default 'accept whatever is in the input' case.
"""
import argparse,collections,fnmatch,json,re
from pathlib import Path
import build
def create(base,rules,allow_missing=False):
    m={'schema':'interal-en-mixed-stage1-input-v1','files':[],'missing':[]}; paths=set()
    for r in rules['groups']:
        files=sorted(p for p in base.glob(r['glob']) if p.is_file())
        if not files:
            if not allow_missing: raise ValueError(f"source missing: {r['glob']}")
            m['missing'].append(r['glob']);continue
        for p in files:
            path=str(p.relative_to(base))
            if path in paths:raise ValueError("two policies for "+path)
            paths.add(path); sources=collections.Counter();licenses=collections.Counter();genres=collections.Counter()
            for d in build.zlines(p):
                s,l,g=d.get('source',''),d.get('license',''),d.get('genre','')
                if not re.fullmatch(r['producer_re'],s) or l not in r['licenses'] or g!=r['genre']: raise ValueError(f"{path}: non-reviewed producer/license/genre {s!r} {l!r} {g!r}")
                if r.get('required_attribution') and not d.get('attribution'): raise ValueError("missing attribution: "+str(d.get('id')))
                if r.get('per_doc_license_in') and not (d.get('attribution') or d.get('license_url')): raise ValueError("missing record-level information")
                sources[s]+=1;licenses[l]+=1;genres[g]+=1
            if not sum(sources.values()):raise ValueError("empty source: "+path)
            m['files'].append(dict(path=path,sha256=build.strong(p),accepted_sources=sorted(set(sources)-set(r.get('exclude_disputed_sources',[]))),accepted_licenses=sorted(licenses),
              source_group=r['key'],rights_evidence_urls=r['rights_evidence_urls'],snapshot=r.get('snapshot'),input_documents=sum(sources.values())))
    return m
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--base',type=Path,required=True);a.add_argument('--rules',type=Path,required=True);a.add_argument('--out',type=Path,required=True);a.add_argument('--allow-missing',action='store_true');x=a.parse_args()
    o=create(x.base,json.loads(x.rules.read_text()),x.allow_missing);build.put_json(x.out,o);print(f"Frozen {len(o['files'])} input packages")

