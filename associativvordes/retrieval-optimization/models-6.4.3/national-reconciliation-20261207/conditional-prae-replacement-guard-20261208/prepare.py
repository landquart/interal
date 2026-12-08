"""Pin the exact still-open retrodict scope and its earlier comparison."""
import argparse,gzip,json,hashlib
from pathlib import Path
p=argparse.ArgumentParser()
for n in ('scan','queue','out'):p.add_argument('--'+n,type=Path,required=True)
a=p.parse_args()
[r]=[q for q in map(json.loads,gzip.open(a.queue,'rt')) if q['reference']=='retrodict\tverb']
s=json.loads(a.scan.read_text())['children'][r['census_key']+':'+str(r['source'][2])]
assert (s['edition'],s['line'],s['slot'],s['raw_sha256'],s['source_sense_id'])==tuple(r['source'])
assert s['glosses']==r['slot']['glosses'] and s['etymology'].splitlines()[-1]=='From retro- + predict.'
a.out.write_text(json.dumps(dict(census_key=r['census_key'],source=r['source'],scope_gloss=s['glosses'],source_equation='From retro- + predict.',documentary_url='https://en.wiktionary.org/wiki/retrodict',recorded_model='stage643:model:dic:en:prefix:before:prae',sense_status='positive formation not settled',negative_finding='Actual surface source replaces pre- with retro-. It does not preserve the earlier pre-/prae- English prediction head. Exact donor and new model remain open; the source scope and historical frequency comparison are retained.'),sort_keys=True,ensure_ascii=False)+'\n')
