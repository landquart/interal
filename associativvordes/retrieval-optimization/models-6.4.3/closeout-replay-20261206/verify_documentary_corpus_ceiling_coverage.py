from pathlib import Path
import collections,json,gzip,sys,hashlib
def read(p):
 with gzip.open(p,'rt') as f:return list(map(json.loads,f))
R,O=map(Path,sys.argv[1:])
a={r['model']:r for r in read(R/'rank/model-audit.jsonl.gz')}
d={r['model']:r for r in read(R/'documentary-outside.jsonl.gz')}
rows=read(O/'outside-source-ceiling-review.jsonl.gz'); c=json.loads((O/'outside-source-ceiling-review-receipt.json').read_text())
assert len(rows)==len({(r['model'],r['key']) for r in rows})==44==c['counts']['inspected_open_headwords_with_typed_incumbent']
expected={(m,z['key'],v['pos'],v['word']) for m,x in d.items() if m in a and a[m]['finite_F'][0]>0 for z in x['observed_outside_candidates'] if z['key'] in dict(a[m]['outside_open']) for v in z['observations']}
got={(x['model'],x['key'],z['POS'],z['word']) for x in rows for z in x['observations']}
assert got==expected
assert len(got)==sum(len(x['observations']) for x in rows)
for x in rows:
 assert a[x['model']]['finite_F'][0]==x['typed_incumbent_lower_F']>0
 assert dict(a[x['model']]['outside_open'])[x['key']]==x['before_upper_F']
 assert 0<=x['after_upper_F']<=x['before_upper_F']
 assert x['strictly_dominated_for_documented_spelling_only']==(x['after_upper_F']<x['typed_incumbent_lower_F'])
 assert not any([x['capture_added'],x['lexical_frequency_added'],x['membership_added']])
 assert all(y['after_IPM'][0]==0 and y['after_IPM'][1]>=y['locked_observed_numeric_floor_for_upper_bound'] for z in x['observations'] for y in z['category_ceiling_evidence'].values())
assert sum(r['strictly_dominated_for_documented_spelling_only'] for r in rows)==c['counts']['strict_conditional_dominations']
assert sum(r['after_upper_F']<r['before_upper_F'] for r in rows)==c['counts']['narrowed_headword_ceilings']
assert hashlib.sha256((O/'outside-source-ceiling-review.jsonl.gz').read_bytes()).hexdigest()==c['output_sha256']
print('rows',len(rows),'unique exact model/key/POS/word',len(got),c['counts'],'sha',c['output_sha256'])
print('strict by language',dict(collections.Counter(r['language'] for r in rows if r['strictly_dominated_for_documented_spelling_only'])))
