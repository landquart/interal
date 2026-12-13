"""Join only exact national senses to D407 rank evidence, preserving missing edges."""
from pathlib import Path
import json, sys, collections

def read(path):
    return json.loads(path.read_text(encoding="utf-8"))

def join(review):
    items=read(Path(__file__).with_name('deferred-d406.json'))['items']
    pending=set()
    for ref,slot,cid,raw in read(review/'open.json'):
        src=json.loads(raw)['source']
        pending.add((ref,cid,tuple(src)))
    assert len(items)==len(pending)==21
    assert pending=={(x['typed_head'],x['census_id'],tuple(x['source'])) for x in items}
    for projection in ('stage643_model_rank','stage643_working_rank'):
        with (review/(projection+'.jsonl')).open() as f:
            models={z['model']:z for z in map(json.loads,f)}
        counts=collections.Counter()
        for x in items:
            observed=[]
            for e in x['projections'][projection]:
                model=models[e['model_id']]
                floor=max((b[0] for b in model['bounds'].values()),default=0)
                matches=[c[-1] for c in model['retained'] if c[1]==x['typed_head']]
                observed.append(dict(model=e['model_id'],floor=floor,live_caps=matches,
                    previous_cap=e['candidate_f_upper'],prior_below_floor=e['candidate_f_upper']<floor))
            state=('no_recorded_edge' if not observed else
                   'still_competes' if any(r['live_caps'] for r in observed) else
                   'prior_cap_dominated' if all(r['prior_below_floor'] for r in observed) else 'requires_alignment')
            counts[state]+=1
            print(json.dumps([projection,x['source_record_id'],x['source_sense'],state,observed],sort_keys=True))
        print(projection,dict(counts))
if __name__=='__main__': join(Path(sys.argv[1]))
