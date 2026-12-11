#!/usr/bin/env python3
"""Replay conservative source-IPM sensitivity thresholds; never impute data."""
import json, math, sys
from pathlib import Path
src=Path(sys.argv[1])
def read(name): return [json.loads(l) for l in (src/name).read_text().splitlines() if l.strip()]
lex={r['lexeme_id']:r for r in read('lexeme-uncertainty-impact.jsonl')}
out=[]
for m in read('model-uncertainty-impact.jsonl'):
    if m['rank_table']!='stage643_model_rank': continue
    for ident in set(m['documented_possible_winners'])-set(m['counterfactual_possible_winners']):
        l=lex[ident]; margin=m['documented_frequency_bounds'][0]-l['counterfactual_F'][1]
        assert margin>0
        limits=[]
        for s in l['unresolved_sources']:
            assert l['language'] in ('ru','fr')
            n=2 if l['language']=='fr' and 'lexik.' in s else 1
            w=1/3
            threshold=n*math.expm1(math.log(301)*min(100,margin/(w*len(l['unresolved_sources'])))/100)
            safe=math.floor(threshold*1e8)/1e8-1e-8
            def f(v): return min(100,100*math.log1p(v)/math.log(301))
            for baseline in (0,.1,1,10,100,300,1000):
                assert w*(f(baseline+safe/n)-f(baseline)) <= margin/len(l['unresolved_sources'])+1e-10
            limits.append(dict(source=s,ipm_exclusive_sufficient=safe,category_weight=w,sources_in_category=n))
        out.append(dict(model=m['model'],lexeme_id=ident,word=l['word'],margin_F=margin,limits=limits,conditional_winner=m['counterfactual_winner']))
assert len(out)==37 and len({r['model'] for r in out})==32
print(json.dumps(sorted(out,key=lambda r:(r['model'],r['lexeme_id'])),ensure_ascii=False,indent=2))
