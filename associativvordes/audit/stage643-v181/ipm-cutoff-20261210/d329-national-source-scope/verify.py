"""Replay source-scoped evidentiary holds against the exact, immutable D328 checkpoint."""
import hashlib
import json
from pathlib import Path
import sqlite3
import subprocess
import sys

def h(s):
    return hashlib.sha256(s.encode()).hexdigest()

base = Path(sys.argv[1]).resolve()
v = 'stage643_v328_effective_scope_formation'
p = Path(__file__).parent
db = sqlite3.connect(base.as_uri()+'?mode=ro&immutable=1', uri=True)
db.execute('pragma query_only=ON')
q = json.loads(subprocess.check_output([sys.executable,str(p/'census.py'),str(base),v]))
assert q['exact_unresolved_scope_counts'] == {'en':103,'de':33}
idx = {(g['language'],g['family'].split(':')[-1],r['ref'],r['source'][1],r['source_slot']): r
       for g in q['cohorts'] for r in g['rows']}
assert len(idx)==136
out=[]
for finding in json.loads((p/'sources.json').read_text(encoding='utf-8')):
    key=tuple(finding[x] for x in ('language','family','ref','raw_id','slot'))
    r=idx[key]
    orig,overlay,assigned,status = db.execute(
        f'SELECT original_slot,development_overlay,exact_whole_slot_model,exact_whole_slot_status FROM {v} WHERE census_id=? AND source_slot=?',
        (r['census_id'],r['source_slot'])).fetchone()
    assert assigned is None and json.loads(orig)['status']=='undecided'
    assert not json.loads(orig)['holds']
    models=[i for (i,) in db.execute('select id from model where language=? and family=? order by id',
                                  (key[0],'et11:family:'+key[1]))]
    assert models and all(x['url'].startswith('https://') for x in (dict(url=s[0]) for s in finding['sources']))
    out.append(dict(finding, exact_source=r['source'],census_id=r['census_id'],
        original_slot_sha256=h(orig),census_sha256=r['prior_census_sha256'],gloss=r['gloss'],
        existing_model_ids=models,neighbor_model_exists=finding['near_model'] in models,
        current_status=status,previous_overlay_sha256=h(overlay) if overlay else None))
assert len(out)==len({(x['census_id'],x['slot']) for x in out})==8
for token in ('instructivus','instructor','inoculatio','praepositio'):
    assert not any(token in model for r in out for model in r['existing_model_ids'])
print(json.dumps(dict(parent='D328-national',open_scopes=q['exact_unresolved_scope_counts'],evidence=out,
   membership_changes=0,rank_changes=0,source_interval_changes=0,production_changed=False,complete=False),
   ensure_ascii=False,indent=2,sort_keys=True))
