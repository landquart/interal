#!/usr/bin/env python3
"""Verify new evidence against locked raw-line cache, not against text snippets."""
import argparse, base64, hashlib, json
from pathlib import Path
from build_pinned_national_source_cache import SOURCE_PINS
from integrate_national_competitor_evidence import aligned_source, load
from reconcile_national_formation import canon, digest, require

def verify_cache(cache_path, expected_cache_sha, packets, l, validator):
    require(digest(cache_path)==expected_cache_sha,'do not trust a mutable cache manifest')
    expected=SOURCE_PINS[l]
    targets={}
    for v in packets:
        require(v['language']==l and v['source']['sha256']==expected,'proof source revision differs')
        targets.setdefault(v['source']['line'],[]).append(v)
    seen=set()
    for x in load(cache_path):
        line=x['line']
        if line not in targets: continue
        require(line not in seen,'duplicate physical cached line')
        raw=base64.b64decode(x['raw_base64'],validate=True)
        raw_digest=hashlib.sha256(raw).hexdigest()
        require(x['source_sha256']==expected and x['raw_sha256']==raw_digest,'cache row proof mismatch')
        doc=json.loads(raw)
        for v in targets[line]:
            require(v['source']['raw_sha256']==raw_digest and validator(doc,v),'cached exact reading mismatch')
        seen.add(line)
    require(set(targets)==seen,'not all source evidence is inside the pinned cache')
    return dict(cache_sha256=expected_cache_sha,source_sha256=expected,physical_lines=len(seen),proof_rows=len(packets),language=l)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--cache',type=Path,required=True);p.add_argument('--cache-sha',required=True)
    p.add_argument('--packet',type=Path,nargs='+',required=True);a=p.parse_args()
    # Other languages have native document-specific checks; this CLI exposes the
    # EN template/meaning-slot profile only. The shared helper accepts a verifier.
    r=verify_cache(a.cache,a.cache_sha,[x for f in a.packet for x in load(f)],'en',aligned_source)
    print(canon(r|{'packet_sha256':{f.name:digest(f) for f in a.packet}}))
