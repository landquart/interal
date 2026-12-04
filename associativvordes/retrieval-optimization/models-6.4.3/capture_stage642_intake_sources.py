"""Supplementary source capture for recovered intake; does not decide admission."""
import argparse, concurrent.futures, gzip, hashlib, json, pathlib, time, collections, datetime
from capture_stage642_pending_sources import raw_url, publisher, fetch
HERE=pathlib.Path(__file__).parent
def run(out):
    start=time.monotonic(); m=HERE/'stage642-intake-source-manifest.json'
    rows=json.loads(m.read_text())['words']; jobs=[]
    assert len(rows)==len({(r['language'],r['word']) for r in rows})
    for r in rows:
        l,w=r['language'],r['word']
        # German original replayed locally; current editions also help disambiguate.
        if l!='en':jobs.append((l,w,'kaikki_native',raw_url(l,w,l)))
        jobs.append((l,w,'kaikki_en',raw_url(l,w,'en')))
        if l!='de':jobs.append((l,w,'publisher',publisher(l,w)))
    out.mkdir(parents=True,exist_ok=True)
    records=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
        for i,r in enumerate(ex.map(fetch,jobs),1):
            records.append(r)
            if i%100==0:print('captured',i,'of',len(jobs),flush=True)
    records.sort(key=lambda r:(r['language'],r['word'],r['kind']))
    raw=(''.join(json.dumps(r,sort_keys=True,ensure_ascii=False,separators=(',',':'))+'\n' for r in records)).encode()
    (out/'stage642-intake-supplemental-sources.jsonl.gz').write_bytes(gzip.compress(raw,mtime=0))
    receipt=dict(manifest_sha256=hashlib.sha256(m.read_bytes()).hexdigest(),capture_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),records=len(records),word_count=len(rows),status_counts=dict(collections.Counter(r['status'] for r in records)),source_counts=dict(collections.Counter(r['kind']+':'+r['status'] for r in records)),sha256=hashlib.sha256(raw).hexdigest(),seconds=time.monotonic()-start,membership_admissions=0,production_changed=False)
    (out/'stage642-intake-supplemental-receipt.json').write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n')
    print(receipt)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=pathlib.Path,required=True);run(p.parse_args().out)
