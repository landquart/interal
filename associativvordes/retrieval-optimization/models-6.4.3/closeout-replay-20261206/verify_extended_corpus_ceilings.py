from pathlib import Path
import collections as C,json,gzip,sys,hashlib
def read(p):
 with gzip.open(p,'rt') as f:return list(map(json.loads,f))
B,R,O=map(Path,sys.argv[1:])
a={r['model']:r for r in read(R/'rank/model-audit.jsonl.gz')}
b={r['model']:r for r in read(B/'rank/model-audit.jsonl.gz')}
d={r['model']:r for r in read(R/'extended-outside.jsonl.gz')}
earlier={(x['model'],z['word'],z['POS']) for x in read(Path('interal643-frequency-frontier129/outside-source-ceiling-review.jsonl.gz')) for z in x['observations']}
q=O/'extended-source-ceilings.jsonl.gz'
rows=read(q); receipt=json.loads((O/'extended-source-ceilings-receipt.json').read_text())
lost={m:old for m,old in b.items() if old['captured_finite_winner'] and m in a and not a[m]['captured_finite_winner']}
expected={(m,c['key'],u['word'],u['pos']) for m,v in d.items() if a[m]['finite_F'][0]>0 for c in v['observed_outside_candidates'] if c['key'] in dict(a[m]['outside_open']) for u in c['observations'] if (m,u['word'],u['pos']) not in earlier}
got={(x['model'],x['key'],x['word'],x['POS']) for x in rows}
assert len(rows)==len(got)==len(expected) and got==expected
counts=C.Counter(); by=C.defaultdict(list)
for x in rows:
 m=x['model'];w=x['word'];pos=x['POS'];k=x['key']
 assert k==w+'\t'+pos and x['typed_incumbent_lower_F']==a[m]['finite_F'][0]>0
 assert x['before_upper_F']==dict(a[m]['outside_open'])[k] and 0<=x['after_upper_F']<=x['before_upper_F']
 assert x['strictly_dominated_for_documented_spelling_only']==(x['after_upper_F']<x['typed_incumbent_lower_F'])
 assert not any([x['capture_added'],x['lexical_frequency_added'],x['membership_added']])
 assert all(v['after_IPM'][0]==0 and v['after_IPM'][1]>=v['locked_observed_numeric_floor_for_upper_bound'] for v in x['category_ceiling_evidence'].values())
 assert x['legacy_prior_capture_lexeme_if_lost']==(lost[m]['captured_finite_winner'] if m in lost else None)
 by[m].append(x)
 counts['narrowed']+=int(x['after_upper_F']<x['before_upper_F'])
 counts['strict']+=int(x['strictly_dominated_for_documented_spelling_only'])
assert receipt['counts']['inspected']==len(rows) and all(receipt['counts'].get(k,0)==v for k,v in counts.items())
assert hashlib.sha256(q.read_bytes()).hexdigest()==receipt['output_sha256']
sensitivity=[]
for m,p in sorted(lost.items()):
 new=a[m]; seen=by[m]; x0=[(x['key'],x['before_upper_F']) for x in seen]
 x1=[(x['key'],x['after_upper_F']) for x in seen if not x['strictly_dominated_for_documented_spelling_only']]
 f=dict(model=m,language=new['language'],prior_captured_lexeme=p['captured_finite_winner'],current_admitted_lexeme=new['admitted_finite_winner'],admitted_choice_unchanged=new['admitted_finite_winner']==p['captured_finite_winner'],
        incumbent_current_lower_F=new['finite_F'][0],before_open_extended_pairs=x0,still_open_extended_pairs=x1,
        other_observed_outside_open=[x for x in new['outside_open'] if x[0] not in {e[0] for e in x0}],unresolved_prior_frontier=new['prior_open'],legacy_inventory_still_invalidated_even_if_all_discovered_competitors_bounded=True,
        no_added_capture=True)
 sensitivity.append(f)
(O/'legacy-capture-sensitivity.json').write_text(json.dumps(sensitivity,sort_keys=True,ensure_ascii=False,indent=2)+'\n')
print('verified exact four-axis tuples',len(got),dict(counts))
print('legacy models',len(sensitivity),'admitted unchanged',sum(x['admitted_choice_unchanged'] for x in sensitivity),'numerical loose comparisons removed',sum(len(x['before_open_extended_pairs'])-len(x['still_open_extended_pairs']) for x in sensitivity))
print('lost legacy models now no open newly added pair',[(x['model'],len(x['before_open_extended_pairs'])) for x in sensitivity if x['before_open_extended_pairs'] and not x['still_open_extended_pairs']])
