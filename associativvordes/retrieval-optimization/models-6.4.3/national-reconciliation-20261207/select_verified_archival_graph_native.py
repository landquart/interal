#!/usr/bin/env python3
"""Preserve reviewer-checked senses after exact cached native edge retrieval."""
import argparse,collections
from pathlib import Path
from integrate_national_competitor_evidence import load
from reconcile_national_formation import canon,digest,require

PIN='660010c0b511c755b1df7d3deb3b944deb3f20e1fd7c0d5db89f0b2999ee232e'
# Batch review of the pinned graph payload only. The slot is not a join key;
# every accepted output retains exact model, source line, POS, and gloss.
REVIEW={
 'causative or exact functional inheritance':(7,8,10,11,15,24,25,26,28,33,34,35,72,73,88,103,105,154,161,162,165,166,167,174,175,177,190,192,193,197,199,200,201,219,220,221,223,227,228,229,238,239),
 'plain or compositional continuation of documented meaning':(1,3,9,18,31,37,38,39,40,41,42,43,69,70,71,74,76,83,86,87,92,93,97,101,102,124,125,126,127,140,144,149,150,155,157,158,159,170,184,185,186,187,188,203,205,206,207,209,211,240),
}
def select(inp,out):
    require(digest(inp)==PIN,'semantic reviewer input changed')
    reasons={i:k for k,vals in REVIEW.items() for i in vals}
    require(len(reasons)==sum(map(len,REVIEW.values())),'duplicate reviewer scope')
    counts=collections.Counter(); found=set()
    with out.open('w') as f:
        for i,k in enumerate(load(inp)):
            if i not in reasons:continue
            for q in k['projections']:
                parent=q['source_graph']['raw_parent'][1]
                yes=[t for t in q['literal_templates'] if t['args'].get('1')=='en' and
                     (parent in [t['args'].get('2'),t['args'].get('3')] or
                      (t['args'].get('2', '').startswith(':') and parent in [t['args'].get('3'),t['args'].get('4')]))]
                require(yes and q['language']=='en' and q['active_bases'] and q['glosses'],'literal review drift')
                q|=dict(reviewer_scope=reasons[i],template_parent_witnesses=yes,reviewed_reading_ordinal=i)
                f.write(canon(q)+'\n');counts[q['lane']]+=1
            found.add(i)
    require(found==reasons.keys(),'reviewed exact scope missed')
    print(canon(dict(projections=dict(counts),unique_reviewed_readings=len(found),sha256=digest(out))))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
    select(a.input,a.output)
