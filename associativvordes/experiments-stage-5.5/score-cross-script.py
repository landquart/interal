"""Score already captured full-source candidates; no feedback into capture."""
import collections,hashlib,json,pathlib,sys,unicodedata,zipfile
from preflight import atomic,read,HERE,sha
sys.path.insert(0,str(HERE.parent/'evaluation-stage-3.4'))
from inputs import source_inputs,canonical,digest,SCHEMA
from capture import make_workload
from evaluate import evaluate
def norm(w):return unicodedata.normalize('NFC',w).lower()
def run(archive,workload,dir,out):
    lock=read(HERE.parent/'evaluation-stage-3.4/input-lock.json')
    with archive.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==lock['artifacts']['15334035661']
    projection=out/'internal_validation';projection.mkdir(parents=True,exist_ok=True)
    prefix='projections/internal_validation/'
    with zipfile.ZipFile(archive) as z:
        ledger=z.read(prefix+'SHA256SUMS.json');assert digest(ledger)==lock['projections']['internal_validation']
        hashes=json.loads(ledger);(projection/'SHA256SUMS.json').write_bytes(ledger)
        for name in ('projection.json','families.jsonl','elements.jsonl','effective_memberships.jsonl','lexemes.jsonl','senses.jsonl'):
            b=z.read(prefix+name);assert digest(b)==hashes[name];(projection/name).write_bytes(b)
    queries,cases,_,frequency=source_inputs('internal_validation',projection)
    assert len(cases)==1736 and all(c['label']=='not_reviewed' for c in cases.values())
    public={q['id']:q for q in read(workload)['queries']}
    assert all(public[qid]==q for qid,q in queries.items())
    observed=collections.defaultdict(set)
    for c in cases.values():observed[c['query_id']].add(norm(c['lemma']))
    captured={q:{'id':q,'status':'incomplete','candidates':[],'diagnostics':{'openVocabularyExhausted':False}} for q in queries}
    receipts={};performance={};sources=set();unreviewed_candidates=0
    for lang in ('de','en','es','fr','it','ru'):
        receipt=read(dir/(lang+'-receipt.json'));file=dir/(lang+'.jsonl')
        assert receipt['language']==lang and receipt['workloadSHA256']==sha(workload)
        with file.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==receipt['sha256']
        assert receipt['oracleEquivalent'] and receipt['membershipClaims']==0
        counts=collections.Counter()
        with file.open(encoding='utf-8') as f:
            for line in f:
                q,w,mask=json.loads(line);assert public[q]['language']==lang and mask in (1,2,3)
                counts[q]+=1
                if q in captured and norm(w) in observed[q]:
                    captured[q]['candidates'].append({'word':w,'channels':[m for bit,m in ((1,'exact'),(2,'approximate')) if mask&bit]})
                else:unreviewed_candidates+=1
        assert all(counts[q]==c['union'] for q,c in receipt['counts'].items())
        receipts[lang]=receipt;performance[lang]=read(dir/(lang+'-performance.json'))
        sources.update(s['id'] for s in receipt['sourceReceipts'])
    assert len(sources)==23
    for q,r in captured.items():
        r['count']=receipts[queries[q]['language']]['counts'][q]['union']
        r['outsideObservation']=r['count']-len(r['candidates'])
    pred={'schema':SCHEMA,'mode':'internal_validation','source_sha':read(HERE/'freeze.json')['candidateSHA'],'algorithm':{'id':'stage55-source-only-formal-plus-existing-ru-cross-script-probe','version':read(HERE/'freeze.json')['candidateSHA'],'configuration':{'sources':23,'query_only':True,'partial_channels':True}},'workload_sha256':digest(canonical(make_workload(queries,cases,frequency))),'capabilities':{'candidate_carrier':True,'membership':False,'frequency_literal':False,'arithmetic':False},'queries':list(captured.values()),'scoped_predictions':[]}
    report=evaluate('internal_validation',projection,None,pred)
    micro=report['sections']['working_etalon']['micro']
    def summary(rows):
        return {'rows':len(rows),'carrierMatches':sum(r['carrier_found'] is True for r in rows),'precision':None,'recall':None,'F1':None}
    rows=report['observations'];bylang={l:summary([r for r in rows if r['language']==l]) for l in receipts}
    bykind={str(k):summary([r for r in rows if (r['element_kind'] or 'unknown')==k]) for k in sorted({r['element_kind'] or 'unknown' for r in rows})}
    short=summary([r for r in rows if len(queries[r['query_id']]['element'])<=3])
    baseline=read(HERE.parent/'evaluation-stage-3.4/results/internal_validation.json')
    output={'schema':'stage55-source-cross-script-audit/1','rows':len(rows),'families':28,'queries':len(queries),'publicQueries':168,'knownLabels':0,'unreviewed':len(rows),'carrierMatches':micro['carrier_found'],'carrierMatchRate':micro['working_carrier_match_rate'],'baselineArchivedCarrierMatches':baseline['sections']['working_etalon']['micro']['carrier_found'],'stage54FiniteProbeCarrierMatches':1154,'candidatePairs':sum(c['union'] for r in receipts.values() for c in r['counts'].values()),'outsideWorkingObservationPairs':unreviewed_candidates,'byLanguage':bylang,'byElementKind':bykind,'shortElement':short,'sourceReceipts':receipts,'performance':performance,'independentTestUsed':False,'precision':None,'recall':None,'F1':None,'CI':None,'p_value':None,'limitations':['post hoc diagnostic of existing cross-script proposal table for Russian; other five languages unchanged; source spelling buckets not scoped identities; not tuning or confirmatory metrics','all validation references unreviewed; no inference of linguistic recall or precision','historical production and stage54 finite probe have different source scope; descriptive comparisons only']}
    atomic(out/'source-only-summary.json',output)
    # Row-level internal-validation answers are not gold and are not exported by this audit.
    print(json.dumps({k:v for k,v in output.items() if k not in ('sourceReceipts','performance')},ensure_ascii=False))
if __name__=='__main__':run(*map(pathlib.Path,sys.argv[1:]))
