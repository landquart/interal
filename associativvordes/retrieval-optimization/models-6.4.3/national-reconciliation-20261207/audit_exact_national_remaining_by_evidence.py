#!/usr/bin/env python3
"""Separate recorded-pool work gates without treating source references as admission."""
import argparse,collections,gzip,hashlib,json
from pathlib import Path
C=collections.Counter
sha=lambda b:hashlib.sha256(b).hexdigest()
def jsonl(p):
 return [json.loads(x) for x in gzip.open(p,'rb')]
def canon(x):
 return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def run(root,out):
 lanes=('less','cond'); counts={}; annotated=[]; pins={}
 for l in lanes:
  f,r,w=[root/l/f'{l}-{n}.jsonl.gz' for n in ('model-census','exact-recorded-competition','residual-scope-coverage')]
  pins[l]={i.name:sha(i.read_bytes()) for i in (f,r,w)}
  m=jsonl(f); rank=jsonl(r); residual=jsonl(w)
  rr=collections.defaultdict(list); tally=collections.defaultdict(C)
  assert len({x['model'] for x in m})==len(m) and len(residual)==36
  assert len({(x['model'],x['rank_ordinal']) for x in rank})==len(rank)
  for x in rank:rr[x['model']].append(x)
  for x in m:
   s=x['current_status']; model=x['model']; a=tally[x['language']]
   rows=rr[model]; a['all_models']+=1
   assert not x['global_certified'] and not x['coverage_complete']
   open_rows=[q for q in rows if q['comparator_can_affect_representative']]
   for q in rows:
    f=q['confirmed_F_floor']; u=q['current_F_upper']
    assert q['comparator_can_affect_representative']==(f is None or u>=f)
    assert q['kind']!='external' or q['ref'] is not None
   wins=x['strict_recorded_pool_representative']
   no_strict_outside_needed=not open_rows
   finite=x['documented_candidates']; intervals=x['current_documented_F_intervals']
   assert {q['lexeme']:q['F'] for q in finite}==intervals
   if wins:
    assert no_strict_outside_needed and x['documented_representative']==wins
    k='strict_recorded_pool'
   elif no_strict_outside_needed and len(x['documented_possible'])>1 and all(q['lexeme'] in intervals for q in finite):
    # This is frequency-only relative to the currently documented and recorded
    # comparisons, not a proof that no additional external words exist.
    cand=x['documented_possible']
    assert len(set(cand))==len(cand) and all(t in intervals for t in cand)
    floor=max(intervals[t][0] for t in cand)
    assert all(intervals[t][1]>=floor for t in cand)
    k='proved_internal_interval_overlap_only_in_current_recorded_pool'
   elif open_rows:
    k='recorded_open_external_or_legacy_scope'
   elif not finite:
    k='empty_exact_documented_candidates'
   else:
    k='other_documented_model_status_needs_separate_review'
   a[k]+=1
   out_rows=[dict(key=o['ref'],kind=o['kind'],ordinal=o['rank_ordinal'],F_upper=o['current_F_upper'],source_status=o['next_verified_scope']) for o in open_rows]
   annotated.append(dict(lane=l,model=model,language=x['language'],family=x['family'],status=s,gate=k,documented_possible=x['documented_possible'],
       exact_documented_F_intervals=intervals,recorded_open=out_rows,full_candidate_population_not_certified=True))
  counts[l]={k:dict(sorted(v.items())) for k,v in sorted(tally.items())}
 out.mkdir(parents=True,exist_ok=True)
 d=gzip.compress(''.join(canon(x)+'\n' for x in sorted(annotated,key=lambda x:(x['lane'],x['language'],x['model']))).encode(),mtime=0)
 (out/'national-remaining-by-evidence.jsonl.gz').write_bytes(d)
 receipt=dict(version=1,lanes_counted_separately=True,counts=counts,input_sha256=pins,output_sha256=sha(d),
     objective_etymological_impossibility_not_inferred=True,frequency_only_relative_to_present_documented_and_recorded_pool=True,no_changes=True)
 (out/'national-remaining-by-evidence-receipt.json').write_text(canon(receipt)+'\n')
 print(canon(receipt))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('export',type=Path);p.add_argument('out',type=Path)
 a=p.parse_args();run(a.export,a.out)
