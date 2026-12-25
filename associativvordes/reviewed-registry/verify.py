from pathlib import Path
import json,sqlite3,sys
from registry import ro
s=ro(sys.argv[1]);c=ro(sys.argv[2]);d=Path(sys.argv[3]);m=json.loads((d/'manifest.json').read_text())
seen=set();n=0;weak=set()
for l in m['languages']:
 obj=json.loads((d/(l+'.json')).read_text())
 for f,cell in obj.items():
  for i,w,sense,model in cell['r']:
   assert i not in seen;seen.add(i);assert s.execute("select family,language,word,sense,model,kind from catalogue where id=?",(i,)).fetchone()==(f,l,w,sense,model,'binding')
  n+=len(cell['r'])
 for f,i in json.loads((d/(l+'.weak.json')).read_text()):weak.add((l,f,i))
assert seen=={x[0] for x in s.execute("select id from catalogue where kind='binding'")} and n==8188
assert weak==set(c.execute('select lang,family,lemma_id from weak_path')) and len(weak)==4329
assert c.execute('select count(*) from historical_lead').fetchone()[0]==697
assert not c.execute("select 1 from primary_result where decision='confirmed'").fetchone()
print('All 8188 route IDs, families, senses and models; 4329 weak path keys; 697 unpromoted leads verified.')

expected=set(s.execute('select n.census_id,n.slot,n.family,n.language,n.status,n.model,r.pos,o.disposition,r.dictionary_id from national n left join national_reading r using(census_id,slot) left join scope_overlay o using(census_id,slot)'))
assert len(expected)==5831 and expected==set(c.execute('select * from original_national'))
assert len([r for r in expected if r[7] is not None])==456
print('All 5831 native keys, reading IDs and original decisions, including 456 scope dispositions, match D423 exactly.')
