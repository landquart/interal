"""Reproduce the exact historical-source boundary audit without changing the index."""
import hashlib,json,sqlite3,sys
from pathlib import Path
src,out=map(Path,sys.argv[1:])
E=Path(__file__).with_name('evidence.json')
physical=hashlib.file_digest(src.open('rb'),'sha256').hexdigest()
assert physical=='0b73ad6c1ab0c6358b70ad0d3c4525051002af4e1ceb3f80ddd59f0c4c0b4962'
h=lambda s:hashlib.sha256(s.encode()).hexdigest()
q=lambda o:json.dumps(o,sort_keys=True,ensure_ascii=False,separators=(',',':'))
data=json.loads(E.read_text(encoding='utf-8')); assert len(data)==7 and len({(x[0],x[1]) for x in data})==7
result=[]
with sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True) as db:
 db.execute('pragma temp_store=MEMORY')
 assert db.execute('pragma quick_check').fetchall()==[('ok',)]
 db.execute('''CREATE TEMP TABLE frontier AS SELECT census_id,source_slot,exact_whole_slot_model,exact_whole_slot_status,development_overlay FROM stage643_v391_effective_scope_formation WHERE exact_whole_slot_status='undecided';''')
 counts=dict(db.execute("SELECT json_extract(payload,'$.language'),count(*) FROM frontier f JOIN stage643_v181_reconciled_census c ON c.id=f.census_id GROUP BY 1"))
 assert counts=={'de':7,'en':32}
 for short,slot,lex,idx,classification,summary,url in data:
  records=db.execute('''SELECT c.id,c.payload,f.exact_whole_slot_model,f.exact_whole_slot_status,f.development_overlay
     FROM frontier f JOIN stage643_v181_reconciled_census c ON c.id=f.census_id WHERE c.id LIKE ? AND f.source_slot=?''',(short+'%',slot)).fetchall()
  assert len(records)==1 and url.startswith('https://')
  id,payload,model,status,prior=records[0]; a=json.loads(payload); row=a['slots'][slot]
  assert (model,status)==(None,'undecided') and not row['holds'] and row['source'][1:3]==[lex,idx]
  result.append(dict(census_id=id,census_sha256=h(payload),family=a['family'],language=a['language'],reference=a['reference'],source_identity=row['source'],slot=slot,prior_overlay_sha256=h(prior) if prior else None,classification=classification,finding=summary,source_url=url,wordformation_closed=False))
b=dict(checkpoint='D391N',physical_sha256=physical,open_by_language=counts,scope_checks=result,rank_changes=0,canonical_changes=0,frequencies_changed=False)
out.write_text(q(b)+'\n',encoding='utf-8');print(h(q(b)+'\n'))
