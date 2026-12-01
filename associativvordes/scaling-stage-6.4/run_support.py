import sys,time,json,sqlite3,concurrent.futures as cf,shutil
from pathlib import Path
R=Path(__file__).parent.resolve(); sys.path[:0]=[str(R/'code'/p) for p in ('scaling-stage-6.3','scaling-stage-6.2','scaling-stage-6.1')]
import pipeline as p
from resource_native import atom,sha,need
out=R/'result';dest=out/'support100';dest.mkdir(exist_ok=True);c=dest/'candidates.sqlite';old=Path('/mnt/data/stage63_work');t=time.monotonic()
if not c.exists():p.sj.make_candidates(out/'native100/native.sqlite',out/'typed100/typed.sqlite',c)
p.prefix(old/'support25/candidates.sqlite',c,['candidate'])
print('CANDIDATES',p.count(p.ro(c),'candidate'),flush=True)
with cf.ProcessPoolExecutor(max_workers=2) as pool:w=list(pool.map(p.wiki_job,[(ed,a,c,dest) for ed,a in [('de',R/'de/german-original.gz'),('ru',R/'ru/ru-original.gz')]]))
v=p.sj.vasmer((c,R/'sources/articles.csv',dest))
for nm in ('wiki-ru','wiki-de','vasmer'):
 with p.ro(dest/(nm+'.sqlite')) as db:
  db.execute('attach database ? as prior',(str(old/'support25'/(nm+'.sqlite')),));db.execute('attach database ? as pc',(str(old/'support25/candidates.sqlite'),))
  # Prior candidate-linked rows must be exactly the full projection. Articles and readings retained unchanged.
  q='select l.* from main.link l join pc.candidate c on c.id=l.candidate'
  for l,r in [(q,'select * from prior.link'),('select * from prior.link',q)]:need(not db.execute(f'select * from ({l}) except select * from ({r})').fetchone(),'link projection '+nm)
  for tab, in db.execute("select name from prior.sqlite_master where type='table' and name not in ('link','checkpoint')"):
   need(not db.execute(f'select * from prior.{tab} except select * from main.{tab}').fetchone(),'evidence projection '+nm+'.'+tab)
 print('PRIOR_EXACT',nm,flush=True)
atom(out/'support100-receipt.json',{'wiki':w,'vasmer':v,'exact_prior_projection':True,'seconds':time.monotonic()-t});print('SUPPORT_COMPLETE',flush=True)
