#!/usr/bin/env python3
"""Read-only rank sensitivity for unresolved model boundaries; no morphology assumption."""
import argparse,collections,gzip,json
from pathlib import Path
from reconcile_national_formation import canon,digest,require
PAIRS={
 'stage643:model:ocul:en:latin-pivot:ocularis':{'et11:membership:135':'extra','et11:membership:137':'peri','et11:membership:134':'intra'},
 'stage643:model:reg:en:latin-pivot:correctus':{'et11:membership:9954':'in'},
 'stage643:model:struct:en:latin-pivot:constructio':{'et11:membership:11284':'re'},
}
def run(root,stage,out):
 report={}
 for lane in ('less','cond'):
  p=root/f'active-handoff-v{stage}'/lane
  r=json.loads((p/f'{lane}-receipt.json').read_text())
  hashes={x['file']:x['sha256']for x in r['outputs']}
  def read(name):
   f=p/f'{lane}-{name}.jsonl.gz';require(digest(f)==hashes[f.name],'audited handoff drift');return map(json.loads,gzip.open(f,'rb'))
  models={x['model']:x for x in read('model-census')if x['model']in PAIRS}
  require(set(models)==set(PAIRS),'current disputed model inventory differs')
  actual=collections.defaultdict(dict);possible_comp=collections.defaultdict(list)
  for z in read('approved-lexeme-frequency-intervals'):
   for x in z['live_scopes']:
    if x['model']in PAIRS:
     actual[x['model']][x['scope']]=dict(lexeme=z['lexeme'],F=z['F'],word=z['word'],exact_sense=x['sense'])
  for x in read('exact-recorded-competition'):
   if x['model']in PAIRS:
    possible_comp[x['model']].append(dict(ref=x['ref'],typed=bool(x['ref'] and '\t'in x['ref']),
       cap_F=x['current_F_upper'],rank_ordinal=x['rank_ordinal']))
  results={}
  for m,d in models.items():
   require(set(PAIRS[m])<=set(actual[m]),'exact candidate scope missing')
   def collapse(xx):
    v={}
    for s,x in sorted(xx.items()):
     key=x['lexeme']; a=v.setdefault(key,dict(word=x['word'],F=x['F'],exact_scopes=[]))
     require(a['F']==x['F'],'inconsistent frozen lexeme interval')
     a['exact_scopes'].append(s)
    lower=max(y['F'][0]for y in v.values())
    possible=sorted(k for k,y in v.items()if y['F'][1]>=lower)
    wd=[k for k in possible if all(k==q or v[k]['F'][0]>y['F'][1] for q,y in v.items())]
    require(len(wd)<=1,'strictity permits at most one')
    return dict(candidates=v,finite_admitted_floor=lower,possible_in_documented_inventory=possible,
       strict_within_admitted_only=wd[0]if wd else None)
   parts=collections.defaultdict(dict)
   for s,x in actual[m].items():parts[PAIRS[m].get(s,'unchanged_earlier_lexical_model')][s]=x
   require(len(parts)==1+len(set(PAIRS[m].values())),'empty hypothetically separate path')
   current=collapse(actual[m]);require(set(current['candidates'])==set(d['current_documented_F_intervals']),'actual admitted model census drift')
   results[m]=dict(current_model_unchanged=current,if_distinct_model_boundaries_were_adopted={k:collapse(x)for k,x in sorted(parts.items())},
     outside_current_comparator_envelopes_held_unassigned=possible_comp[m],existing_rank_status=d['current_status'],
     comparison_level='firm within admitted lexeme intervals only, neither complete candidate coverage nor effective/P ranking',
     no_morphology_or_scope_or_frequency_mutation=True)
  report[lane]=dict(pinned_sqlite_sha256=r['database_sha256'],models=results)
 out.write_text(canon(dict(stage=stage,no_preference_inferred=True,methodology_distinct_prefix_is_possible_not_automatic=True,
    existing_owner_DA_and_PON_choices_not_reopened=True,lanes=report,top_five_and_global_results_not_inferred=True))+'\n')
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('root','out'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--version',type=int,required=True)
 z=p.parse_args();run(z.root,z.version,z.out)
