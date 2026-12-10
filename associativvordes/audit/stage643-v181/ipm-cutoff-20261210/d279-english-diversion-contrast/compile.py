"""Combine independently rechecked exact diversion and attribution source carriers."""
import json,subprocess,sys
from pathlib import Path
src=Path(sys.argv[1]); d=Path(__file__).parent
rows=[]
for file in ('compile-vert.py','compile-tribu.py'):
 a=json.loads(subprocess.check_output([sys.executable,str(d/file),str(src)]))
 assert a['recorded_only'] and len(a['records'])==2
 rows.extend(a['records'])
assert len(rows)==4 and all(z['maximum_possible_F']<z['F'][0] and z['recorded_only'] and not z['global_certified'] for z in rows)
print(json.dumps(dict(records=sorted(rows,key=lambda a:(a['rank_table'],a['model'])),recorded_only=True),ensure_ascii=False,sort_keys=True,indent=2))
