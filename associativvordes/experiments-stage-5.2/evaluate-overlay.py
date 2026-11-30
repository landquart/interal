"""Evaluate archive overlay retrieval on the locked 3.4 development frame.

Candidate extraction receives only query forms/observed spellings, not labels.
No cross-source sense equivalence or membership is emitted.
"""
import argparse, collections, json, pathlib, sqlite3, sys, unicodedata
HERE=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'evaluation-stage-3.4'))
from inputs import SCHEMA,source_inputs,canonical,digest
from capture import make_workload
from evaluate import evaluate
from artifacts import atomic

def norm(s):return unicodedata.normalize('NFC',s).lower()
def run(dbfile,projection,annotations,out):
 queries,cases,_,freq=source_inputs('development',projection,annotations)
 workload=make_workload(queries,cases,freq)
 db=sqlite3.connect('file:'+str(dbfile.resolve())+'?mode=ro',uri=True)
 receipt=json.loads(db.execute("SELECT value FROM metadata WHERE key='receipt'").fetchone()[0])
 assert receipt['independentTestUsed'] is False
 # Resolve registered family IDs using exact existing scope records, no
 # string-derived root or matching of normative forms.
 mapping={}
 for family,element in db.execute('SELECT DISTINCT json_extract(id,\'$[0]\'),element FROM scope WHERE json_extract(id,\'$[0]\') IS NOT NULL'):
  assert family not in mapping or mapping[family]==element
  mapping[family]=element
 wanted=collections.defaultdict(list)
 hits=collections.defaultdict(dict)
 for q in workload['queries']:
  e=mapping.get(q['family_id'])
  if e:
   for w in q['observe']:wanted[(e,q['language'],norm(w))].append(q['id'])
 for e,l,w,mask in db.execute('SELECT element,language,lemma,partmask FROM bucket ORDER BY element,language,lemma'):
  for qid in set(wanted.get((e,l,norm(w)),[])):
   hits[qid][w]=mask
 db.close()
 masks={'integrated49':1,'corpus45':2,'morph45':12,'context45':16,'restored_union':31}
 reports={};rows={}
 for name,bit in masks.items():
  prediction={'schema':SCHEMA,'mode':'development','workload_sha256':digest(canonical(workload)),
    'algorithm':{'id':name,'version':receipt['base'],'configuration':{'archivePins':receipt['pins'],'partitionMask':bit}},
    'capabilities':{'candidate_carrier':True,'membership':False,'frequency_literal':False,'arithmetic':False},
    'queries':[{'id':q['id'],'status':'incomplete','candidates':[{'word':w,'channel':name} for w,m in hits[q['id']].items() if m&bit],
      'diagnostics':{'scope':'finite archived inventory; observed carrier filter','registeredFamilyCovered':q['family_id'] in mapping}} for q in workload['queries']],
    'scoped_predictions':[]}
  atomic(out/(name+'-predictions.json'),canonical(prediction))
  report=evaluate('development',projection,annotations,prediction)
  atomic(out/(name+'-report.json'),canonical(report))
  rows[name]={r['id']:r for r in report['observations']}
  reports[name]=report
 def summarize(rs):
  c=collections.Counter(r['label'] for r in rs);h=collections.Counter(r['label'] for r in rs if r['carrier_found'])
  return {'observations':len(rs),'labels':dict(c),'hits':dict(h),'knownPositiveRecall':h['confirmed']/c['confirmed'] if c['confirmed'] else None}
 summaries={}
 for name,r in reports.items():
  rs=r['observations']
  summaries[name]={'allTiers':{k:v['micro'] for k,v in r['sections'].items()},
    'coveredTiers':{tier:summarize([x for x in rs if x['tier']==tier and x['family_id'] in mapping]) for tier in r['sections']},
    'coveredByLanguage':{l:{tier:summarize([x for x in rs if x['language']==l and x['tier']==tier and x['family_id'] in mapping]) for tier in r['sections']} for l in ['en','de','fr','es','it','ru']}}
 a,b=rows['integrated49'],rows['restored_union']
 assert a.keys()==b.keys()
 changes=[{'id':k,'family':r['family_id'],'language':r['language'],'tier':r['tier'],'lemma':r['lemma'],'label':r['label'],'before':r['carrier_found'],'after':b[k]['carrier_found']} for k,r in a.items() if r['carrier_found']!=b[k]['carrier_found']]
 assert not any(c['before'] and not c['after'] for c in changes)
 # Rank diagnostics use the existing literal-F intervals from 3.2, never
 # infer sense IPM or introduce a frequency threshold for admission.
 frows={};fobs=collections.defaultdict(list)
 for name in ('reviewed','probability'):
  for line in (annotations/(name+'-conditional-F.jsonl')).read_text().splitlines():
   x=json.loads(line);assert x['scope']=='conditional_literal_F' and x['sense_IPM'] is None
   assert x['case_id'] not in frows;frows[x['case_id']]=x
  for line in (annotations/(name+'-frequency-observations.jsonl')).read_text().splitlines():
   x=json.loads(line);assert x['scope']=='literal_spelling_not_sense';fobs[x['case_id']].append(x)
 ranked=[]
 for k,r in b.items():
  if r['label']!='confirmed' or r['family_id'] not in mapping or k not in frows:continue
  x=frows[k]
  ranked.append({'id':k,'family':r['family_id'],'language':r['language'],'lemma':r['lemma'],'tier':r['tier'],
    'F_min':x['F_min'],'F_max':x['F_max'],'senseIPM':None,
    'baselineFound':a[k]['carrier_found'],'restoredFound':r['carrier_found'],'sourceObservations':fobs[k]})
 ranked.sort(key=lambda r:(-(r['F_min'] if r['F_min'] is not None else -1),r['id']))
 curve=[]
 for tier in sorted(set(r['tier'] for r in ranked)):
  group=[r for r in ranked if r['tier']==tier]
  # At each observed lower-bound value, include all ties, expose intervals,
  # and never claim the lower-bound order is the true frequency order.
  for low in sorted({r['F_min'] for r in group if r['F_min'] is not None},reverse=True):
   cohort=[r for r in group if r['F_min'] is not None and r['F_min']>=low]
   curve.append({'tier':tier,'observedLowerBound':low,'count':len(cohort),
    'baselineHits':sum(r['baselineFound'] for r in cohort),'restoredHits':sum(r['restoredFound'] for r in cohort)})
 frequencyDiagnostics={'scope':'literal F, not a confirmed sense-specific frequency or representative',
   'knownPositiveRows':ranked,'observedLowerBoundRecallCurve':curve,
   'remainingMisses':[r for r in ranked if not r['restoredFound']]}
 result={'schema':'interal-stage52-overlay-evaluation/1','queries':len(queries),'observations':len(cases),
   'coveredFamilies':len(mapping),'allDevelopmentFamilies':len({q['family_id'] for q in queries.values()}),
   'workloadSHA256':digest(canonical(workload)),'frequencyDiagnostics':frequencyDiagnostics,'methods':summaries,'changes':changes,'knownPositiveGains':sum(c['label']=='confirmed' and c['after'] for c in changes),
   'knownPositiveLosses':0,'independentTestUsed':False,'absoluteRecall':None,
   'scope':'same 3.4 development projection; archive coverage expansion, not new algorithm accuracy'}
 atomic(out/'summary.json',canonical(result))
 print(json.dumps({k:v for k,v in result.items() if k not in ('methods','changes','frequencyDiagnostics')},ensure_ascii=False))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('database',type=pathlib.Path);p.add_argument('projection',type=pathlib.Path);p.add_argument('annotations',type=pathlib.Path);p.add_argument('output',type=pathlib.Path)
 a=p.parse_args();run(a.database,a.projection,a.annotations,a.output)
