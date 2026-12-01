"""Independent Decimal oracle from stage 3.3, not engine formulas."""
import json,sys,pathlib
from decimal import Decimal
HERE=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'evaluation-stage-3.3'))
import reference as oracle
d=json.loads(pathlib.Path(sys.argv[1]).read_text())
def obs(rows):return {r['sourceId']:{'state':'ambiguous','lo':r['ipm'][0],'hi':r['ipm'][1]} for r in rows}
def pair(a,b):
 assert len(a)==len(b)
 for x,y in zip(a,b):
  if x is None or y is None:assert x is y
  else:assert abs(float(x)-y)<1e-10,(x,y)
def check(expected,actual):
 pair(expected['F'],actual['interval']);pair(expected['weighted_IPM'],actual['weightedIpm'])
 for k,v in expected['category_mean_IPM'].items():
  pair(v,actual['categories'][k]['averageIpm']);pair(expected['category_F'][k],actual['categories'][k]['F'])
  assert abs(float(expected['weights'][k])-actual['categories'][k]['weight'])<1e-12
for c in d['controls']:check(oracle.frequency({s['id']:s['category'] for s in c['sources']},obs(c['observations'])),c['actual'])
for c in d['affix']:
 selected=[{'lemma_id':r['scope']['lexemeId'],'model_id':r['modelId'],'membership':'confirmed','correspondence':'admissible','observations':obs(r['frequency']['observations'])} for r in c['rows']]
 check(oracle.affix_frequency({s['id']:s['category'] for s in c['sources']},selected),c['actual'])
for r in d['ranking']:
 a,b=r['full'],r['fast']
 if b['stopped']:assert oracle.can_stop(**b['stopProof'])
 scores={m['id']:tuple(map(Decimal,map(str,m['score']))) for m in a['evaluated']}
 expected=sorted(k for k,(_,hi) in scores.items() if sum(lo>hi for lo,_ in scores.values())<5)
 assert expected==b['possible']
print(json.dumps({'oracle':'stage3.3 Decimal reference','F':len(d['controls']),'affix':len(d['affix']),'ranking':len(d['ranking']),'verifiedStops':sum(r['fast']['stopped'] for r in d['ranking']),'independentTestUsed':False}))
