"""Real archive integration test; no synthetic linguistic evidence."""
import json, pathlib, sqlite3, sys, tempfile
import replay
base,delta,out=map(pathlib.Path,sys.argv[1:4])
out.mkdir(parents=True,exist_ok=True)
a=out/'archive.sqlite';b=out/'reverse.sqlite'
assert not a.exists() and not b.exists()
cut=replay.run(base,delta,a,100,interrupt=5)
assert cut['interrupted'] and cut['committedUnits']==5
res=replay.run(base,delta,a,100)
rev=replay.run(base,delta,b,100,reverse=True)
repeat=replay.run(base,delta,a,100)
assert res['counts']==rev['counts']==repeat['counts']=={'candidate':1440030,'origin_base':1652440,'origin_delta':2624,'scope':151,'scope_base':151}
assert repeat['skipped']==24 and res['skipped']==5
assert res['byLanguage']==rev['byLanguage'] and len(res['byLanguage'])==6
assert res['scopeStatus']==rev['scopeStatus']
assert all(not any(x) for r in (res,rev,repeat) for x in r['diff'].values())
with tempfile.TemporaryDirectory() as t:
 p=pathlib.Path(t);q=p/'q.sqlite';bad=p/'bad.zip';bad.write_bytes(b'broken')
 for invalid in (p/'missing.zip',bad):
  try:replay.run(invalid,delta,q,1)
  except (FileNotFoundError,ValueError):pass
  else:raise AssertionError('bad source accepted')
 first=replay.run(base,delta,q,1)
 second=replay.run(base,delta,q,5)
 assert set(first['completedElements'])<set(second['completedElements'])
 try:replay.run(base,delta,q,1)
 except ValueError:pass
 else:raise AssertionError('unsafe shrink accepted')
 with sqlite3.connect(q) as db:
  row=db.execute('SELECT element,language,lemma FROM candidate LIMIT 1').fetchone()
  db.execute('DELETE FROM candidate WHERE (element,language,lemma)=(?,?,?)',row)
 try:replay.run(base,delta,q,5)
 except ValueError:pass
 else:raise AssertionError('corrupt checkpoint accepted')
(out/'results.json').write_text(replay.canon({'cut':cut,'resumed':res,'reverse':rev,'repeat':repeat,'subset1':first,'subset5':second,'faultChecksPassed':True,'stage61Complete':False})+'\n')
print('Real archived data integration checks passed; no new membership claim.')
