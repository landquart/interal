import sys,time,json,sqlite3,concurrent.futures as cf
from pathlib import Path
R=Path(__file__).parent.resolve(); sys.path[:0]=[str(R/'code'/p) for p in ('scaling-stage-6.3','scaling-stage-6.2','scaling-stage-6.1')]
import typed_cache as tc
from resource_native import atom,sha,need,selected
frame=R/'result/frame.sqlite'; tc.FRAME=sha(frame);out=R/'result';cache=R/'typed-cache';cache.mkdir(exist_ok=True)
old=Path('/mnt/data/stage63_work/typed25/typed.sqlite');t=time.monotonic()
with cf.ProcessPoolExecutor(max_workers=2) as pool:r=list(pool.map(tc.build,[(ed,str(a),str(frame),str(cache),100) for ed,a in [('de',R/'de/german-original.gz'),('ru',R/'ru/ru-original.gz')]]))
full=tc.materialize(frame,cache,out/'typed100',100,old)
with sqlite3.connect(out/'typed100/typed.sqlite') as d:
 d.execute('attach database ? as prior',(str(old),))
 for tab in ('seed','article','link'):need(not d.execute(f'select * from prior.{tab} except select * from main.{tab}').fetchone(),'prior loss '+tab)
 need(d.execute('select count(*) from seed').fetchone()[0]==14314,'typed total')
# independent clean materialization using exactly the pinned 100% source shards
other=tc.materialize(frame,cache,R/'typed100-replay',100)
tc.eq(out/'typed100/typed.sqlite',R/'typed100-replay/typed.sqlite',['seed','article','link'])
atom(out/'typed100-receipt.json',{'full':full,'clean':other,'cache':r,'full_vs_incremental_equal':True,'seconds':time.monotonic()-t});print('TYPED_COMPLETE',full,flush=True)
