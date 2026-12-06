#!/usr/bin/env python3
"""Build a finite-only observation overlay; never mark captured or complete."""
import collections,gzip,hashlib,json,sys
from pathlib import Path
w,d,p=map(Path,sys.argv[1:])
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def load(p):
    with gzip.open(p,'rt') as f:return list(map(json.loads,f))
def pack(p,ls):
    with p.open('wb') as f,gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0) as g:
        for x in ls:g.write((json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode())
sr=json.loads((d/'frontier126-spelling-receipt.json').read_text())
assert sha(w/'index.sqlite')==sr['index_sha256']
bounds=d/'frontier126-outside-conditional-bounds.jsonl.gz'
assert sha(bounds)==sr['output_sha256']
prev=p/'cross-source-model-frontier-ranking.jsonl.gz'
old={r['model']:r for r in load(prev)}
group=collections.defaultdict(dict)
clitic=0
for x in load(bounds):
    if x['every_captured_reading_an_inflection_with_clitic']:
        clitic+=1; continue
    i=x['model']; assert i not in old
    word=x['word']
    r=group[i].setdefault(word,{'key':word,'observations':[],'highest_observed_ceiling':0,
        'every_observed_reading_is_excluded_from_this_model_only':False,
        'every_observed_reading_is_grammatical_or_owner_excluded':False})
    r['highest_observed_ceiling']=max(r['highest_observed_ceiling'],x['conditional_F_without_positive_lexical_claim'][1])
    r['observations'].append({'word':word,'pos':x['pos'],'source_loci':[[a['source_pin'],a['line'],a['raw_sha256']] for a in x['articles']]})
out=[{'model':k,'outside_frontier_capture':'finite_documentary_only','finite_documentary_only':True,'global_candidate_inventory_closed':False,
      'observed_outside_candidates':list(sorted(v.values(),key=lambda x:x['key']))} for k,v in sorted(group.items())]
par=d/'frontier126-partial-rank-overlay.jsonl.gz';pack(par,out)
full=d/'frontier126-rank-old-plus-partial.jsonl.gz';pack(full,[r for _,r in sorted({**old,**{r['model']:r for r in out}}.items())])
# Keep the patch isolated until the owning agent decides whether to stage it.
src=(p/'closeout-replay-20261206/rank_closeout_frequency.py').read_text()
assert 'outside_fully_captured=set(outside)' in src
src=src.replace('outside_fully_captured=set(outside)', '''# A discovery-only overlay may widen the envelope but never close a model pool.
    outside_fully_captured={i for i,r in outside.items()
                            if r.get('outside_frontier_capture')!='finite_documentary_only'}''')
assert 'if alias not in outside or canon not in outside:' in src
src=src.replace('if alias not in outside or canon not in outside:', 'if alias not in outside_fully_captured or canon not in outside_fully_captured:')
(d/'rank_closeout_frequency_partial_safe.py').write_text(src)
receipt={'partial_models':len(out),'candidate_headwords':sum(len(v) for v in group.values()),'clitic_rows_held':clitic,
    'input_routes':sr['outside_routes'],'nonclitic_observed_routes':sr['outside_routes']-clitic,
    'merged_POS_route_duplicates':sr['outside_routes']-clitic-sum(len(v) for v in group.values()),
    'overlay_sha256':sha(par),'merged_sha256':sha(full),'old_frontier_sha256':sha(prev),'catalog_mutation':False,
    'added_capture_claims':0,'index_sha256':sr['index_sha256']}
(d/'frontier126-partial-rank-overlay-receipt.json').write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n')
print(receipt)
