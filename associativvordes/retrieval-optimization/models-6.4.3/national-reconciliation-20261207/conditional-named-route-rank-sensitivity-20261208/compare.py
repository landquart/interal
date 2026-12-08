"""Nonmutating counterfactual comparison for explicitly named lexical routes.
A typed cap computed from archived same-language data may bound the same lexeme
regardless of placement. It does not bound any completely new model's P.
"""
import argparse,json,sqlite3
from pathlib import Path
p=argparse.ArgumentParser()
for n in ('base','inventory','plan','out'):p.add_argument('--'+n,type=Path,required=True)
a=p.parse_args()
c=sqlite3.connect(a.base.resolve().as_uri()+'?immutable=1',uri=True)
v=json.loads(a.inventory.read_text())['scopes']
plans=json.loads(a.plan.read_text())
assert len(v)==21
out=[]
for x in v:
 ref=x['reference'];w=ref.split('\t')[0]
 if w not in plans: continue
 plan=plans[w]
 old=[r for r in x['comparisons'] if r['model']==plan['archived_model']]
 assert len(old)==1 and old[0]['typed_bound'] is not None
 cap=old[0]['typed_bound'];ranks=[]
 source=x['source'];assert source and ref.endswith('\tnoun')
 for model in plan['named_models']:
  r=list(c.execute('select rank_table,payload from stage643_current_recorded_pool where model=? order by rank_table',(model,)))
  assert [t for t,_ in r]==['stage643_model_rank','stage643_working_rank']
  d,e=[json.loads(o) for _,o in r]
  keys=('language','family','representative_F_lower','documented_representative')
  assert tuple(d[k] for k in keys)==tuple(e[k] for k in keys)
  assert d['family']==x['family'] and d['language']=='en'
  lower=d['representative_F_lower'];rep=d['documented_representative']
  ranks.append(dict(model=model,documented_representative=rep,lower_F=lower,
                    typed_upper_F=cap,margin_F=lower-cap if rep and lower is not None else None,
                    strict_below=bool(rep and lower is not None and cap<lower)))
 out.append(dict(reference=ref,family=x['family'],stable_sense_id=source[4],source_slot=source[2],routes=ranks,
                 strict_below_all_named=all(r['strict_below'] for r in ranks),sources=plan['sources']))
assert len(out)==4
d=dict(rows=out,source_scope='only the physical slots and named existing models; alternative standalone model, membership, P and corpus coverage not certified')
a.out.write_text(json.dumps(d,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
for x in out:print(x['reference'],x['source_slot'],[(y['model'],y['margin_F'])for y in x['routes']])
