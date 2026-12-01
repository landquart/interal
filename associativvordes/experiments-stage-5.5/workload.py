"""Export queries from element/family records ONLY; no member or sense table in capture."""
import hashlib,json,pathlib,sys,zipfile
from preflight import atomic,read,HERE
def extract_queries(archive,out):
    lock=read(HERE.parent/'evaluation-stage-3.4/input-lock.json')
    with archive.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==lock['artifacts']['15334035661']
    prefix='projections/internal_validation/'
    with zipfile.ZipFile(archive) as z:
        ledger=z.read(prefix+'SHA256SUMS.json')
        assert hashlib.sha256(ledger).hexdigest()==lock['projections']['internal_validation']
        hashes=json.loads(ledger)
        def get(name):
            b=z.read(prefix+name);assert hashlib.sha256(b).hexdigest()==hashes[name]
            return b
        assert json.loads(get('projection.json'))['split']=='internal_validation'
        families=list(map(json.loads,get('families.jsonl').splitlines()))
        elements={r['id']:r for r in map(json.loads,get('elements.jsonl').splitlines())}
        queries=[{'id':f['id']+'/'+lang,'family_id':f['id'],'language':lang,'element':elements[f['element_id']]['form'],'target_meaning':f['meaning'],'element_kind':elements[f['element_id']].get('kind')} for f in families for lang in ('de','en','es','fr','it','ru')]
        assert len(families)==28 and len(queries)==168 and len({q['id'] for q in queries})==168
    atomic(out,{'schema':'stage55-source-only-queries/1','mode':'internal_validation','queries':sorted(queries,key=lambda q:q['id']),'inputTables':['projection.json','families.jsonl','elements.jsonl'],'independentTestUsed':False})
if __name__=='__main__':extract_queries(pathlib.Path(sys.argv[1]),pathlib.Path(sys.argv[2]))
