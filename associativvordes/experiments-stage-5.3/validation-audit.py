"""Read only the frozen internal-validation projection; do not tune or inspect independent test."""
import hashlib,json,pathlib,subprocess,sys,zipfile,collections
HERE=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'evaluation-stage-3.4'))
from inputs import source_inputs,canonical,digest,read,SCHEMA
from capture import make_workload
from evaluate import evaluate
from artifacts import atomic
PIN='d408fdc5db3f9c284590dd6909a8dbf942774b9e'
archive,destination=map(pathlib.Path,sys.argv[1:3])
lock=read(HERE.parent/'evaluation-stage-3.4/input-lock.json')
with archive.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==lock['artifacts']['15334035661']
projection=destination/'internal_validation';projection.mkdir(parents=True,exist_ok=True)
prefix='projections/internal_validation/'
names=['projection.json','families.jsonl','elements.jsonl','effective_memberships.jsonl','lexemes.jsonl','senses.jsonl','correspondences.jsonl']
with zipfile.ZipFile(archive) as z:
 ledger=z.read(prefix+'SHA256SUMS.json');assert digest(ledger)==lock['projections']['internal_validation']
 hashes=json.loads(ledger);atomic(projection/'SHA256SUMS.json',ledger)
 for name in names:
  b=z.read(prefix+name);assert digest(b)==hashes[name];atomic(projection/name,b)
queries,cases,_,frequency=source_inputs('internal_validation',projection)
assert all(r['label']=='not_reviewed' for r in cases.values())
def table(name):return {r['id']:r for r in map(json.loads,(projection/name).read_text().splitlines())}
families=table('families.jsonl');members=table('effective_memberships.jsonl');correspondences=table('correspondences.jsonl')
scopes=[]
for cid,c in sorted(cases.items()):
 m=members[cid];r=correspondences.get(m['correspondence_id'])
 assert r and r['lexeme_id']==c['lexeme_id'] and r['sense_id']==c['sense_id']
 q=dict(familyId=c['family_id'],elementId=families[c['family_id']]['element_id'],language=c['language'],lemma=c['lemma'],lexemeId=c['lexeme_id'],senseId=c['sense_id'],nationalForm=r['form'])
 scopes.append({'id':cid,'q':q})
payload={'split':'internal_validation','scopes':scopes}
raw=json.loads(subprocess.check_output(['node',str(HERE/'validation-probe.mjs')],input=canonical(payload)))
reports={}
for name,rows in raw['predictions'].items():
 pred={'schema':SCHEMA,'mode':'internal_validation','source_sha':PIN,'algorithm':{'id':'stage53-'+name+'-scope-probe','version':PIN,'configuration':{'scope':'exact identifiers, no carrier or new source graph','frozen_before_validation':True}},
 'workload_sha256':digest(canonical(make_workload(queries,cases,frequency))),
 'capabilities':{'candidate_carrier':False,'membership':True,'frequency_literal':False,'arithmetic':False},
 'queries':[{'id':k,'status':'incomplete','candidates':[]} for k in sorted(queries)],'scoped_predictions':rows}
 report=evaluate('internal_validation',projection,None,pred)
 atomic(destination/(name+'-predictions.json'),canonical(pred));atomic(destination/(name+'-report.json'),canonical(report))
 reports[name]=report
assert [r['prediction'] for r in reports['baseline']['observations']]==[r['prediction'] for r in reports['scoped']['observations']]
summary={'schema':'stage53-validation-scope-audit/1','frozenAlgorithmSHA':PIN,'families':len(families),'cases':len(cases),
 'queries':len(queries),'labels':dict(collections.Counter(r['label'] for r in cases.values())),
 'sourceGraphCovered':raw['sourceGraphCoverage'],'results':{k:{n:r['micro'] for n,r in v['sections'].items()} for k,v in reports.items()},
 'byLanguage':dict(collections.Counter(r['language'] for r in cases.values())),
 'byElementKind':dict(collections.Counter(r['element_kind'] or 'unknown' for r in cases.values())),
 'sameDecisions':True,'scientificGeneralization':'unmeasurable: no exact independently reviewed identity, proof or membership labels in validation scope',
 'independentTestUsed':False,'usedForTuning':False,'productionChanged':False}
atomic(destination/'summary.json',canonical(summary));print(json.dumps(summary,ensure_ascii=False))
