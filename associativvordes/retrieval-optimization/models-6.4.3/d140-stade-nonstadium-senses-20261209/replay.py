"""Issue a read-only receipt for three distinct frozen STADE noun scopes."""
import gzip, hashlib, json, sys, zipfile
from pathlib import Path

def sha(data):
    return hashlib.sha256(data).hexdigest()

def need(value, message):
    if not value:
        raise ValueError(message)

archive, page, out = map(Path, sys.argv[1:])
pins = {'archive': '85f9bfb4a0e7180c2e6cfd1daf3b543bf8326b39923f526ed79e30e7c0c649e7',
        'queue': 'b6ed6ea3ababfe366abef6a1e14aab7e399151af0972e683d98bd8e00ce380ae',
        'scan': '9afac6fc8caadd5d55977f98541db2413d6064ca84257f0d634d7596fe77519c'}
need(sha(archive.read_bytes())==pins['archive'] and sha(page.read_bytes())==pins['scan'], 'incorrect input bytes')
with zipfile.ZipFile(archive) as z:
    data = z.read('v181/remaining.jsonl.gz')
need(sha(data)==pins['queue'], 'frozen queue hash mismatch')
rows = [json.loads(line) for line in gzip.decompress(data).splitlines()]
exact = {(r['family'], r['census_key'], tuple(r['slot']['source'])):r for r in rows}
need(len(rows)==len(exact)==551, 'incomplete or duplicate queue')
expect = {
    126071: ('A chief town in an area or country.', 'exact_sense_ambiguous_between_readings'),
    126072: ('Fabric or textiles from or similar to those of Stade.', 'textile_attested_toponym_hypothesis_unproven'),
    126073: ('A station for ships, as an anchorage or wharf.', 'documentary_base_with_separate_registry_gate'),
}
out_rows=[]
for k,r in sorted(exact.items(), key=lambda pair: pair[0][2][1]):
    family,census,src=k
    if src[1] not in expect: continue
    g,gate=expect[src[1]]
    need(family=='et11:family:st' and r['reference']=='stade\tnoun' and r['language']=='en'
         and src[2]==0 and r['slot']['glosses']==[g], 'source identity or scope mismatch')
    out_rows.append({'scope_key':k,'gloss':g,'disposition':gate})
need(len(out_rows)==3, 'missing or duplicated scope')
out.write_text(json.dumps({'schema':'stage643-d140-stade-nonstadium/1', 'pins':pins,
   'ned_printed_page':760,'ned_leaf':770,'exact_reviews':out_rows,'accepted_scopes':0,
   'membership_writes':0,'registry_writes':0,'frequency_writes':0,'rank_writes':0},sort_keys=True,indent=2)+'\n')
