from pathlib import Path
import sys,sqlite3,time,json
ROOT=Path(__file__).parent.resolve()
sys.path.insert(0,str(ROOT/'code/scaling-stage-6.3'))
import resource_native as r
n=r.n
prior=Path('/mnt/data/stage63_work/native25/native.sqlite')
def import_prior(d,prior,allowed):
    with n.ro(prior) as p,d:
        old=n.verify_completed(p);r.need(set(old)==set(allowed[:54905]),'prior prefix')
        for a in sorted(old):
            c=p.execute('select * from candidate where anchor=? order by anchor,native_id',(a,)).fetchall();e=p.execute('select * from evidence where anchor=? order by anchor,line,parent',(a,)).fetchall()
            x=n.compute(a);r.need((c,e,x[3])==(x[1],x[2],old[a]),'prior source regression '+a)
            d.executemany('insert into candidate values (?,?,?,?,?,?)',c);d.executemany('insert into evidence values (?,?,?,?,?,?)',e);d.execute('insert into completed values (?,?)',(a,x[3]))
r.import_prior=import_prior
out=ROOT/'result/native100';frame=ROOT/'result/frame.sqlite';cache=ROOT/'cache';sources=ROOT/'sources'
t=time.monotonic();crash_seconds=None
if not (out/'native.sqlite').exists():
 try:r.execute(sources,frame,cache,out,pct=100,workers=4,prior=prior,reverse=True,crash=True,min_memory=64*1024**2)
 except r.BrokenProcessPool:crash_seconds=time.monotonic()-t
 else:raise RuntimeError('expected worker failure')
with n.ro(out/'native.sqlite') as d: before=len(n.verify_completed(d))
r.need(54905<before<=219619,'checkpoint count')
res=r.execute(sources,frame,cache,out,pct=100,workers=4,reverse=True,min_memory=64*1024**2)
# Independent complete per-anchor recomputation against the same immutable graph.
t2=time.monotonic()
with n.ro(out/'native.sqlite') as d:
 for a,h in d.execute('select anchor,digest from completed order by anchor'):
  x=n.compute(a);r.need(x[3]==h,'full oracle '+a)
 d.execute('attach database ? as prior',(str(prior),))
 for tab in ('candidate','evidence','completed'):
  r.need(not d.execute(f'select * from prior.{tab} except select * from main.{tab}').fetchone(),'prior loss '+tab)
receipt={'full':res,'prior_25_units':54905,'checkpoint_units':before,'crash_seconds':crash_seconds,'all_219619_native_digests_independently_recomputed':True,'exact_25pct_subset':True,'oracle_seconds':time.monotonic()-t2,'total_seconds':time.monotonic()-t}
r.atom(ROOT/'result/native100-receipt.json',receipt);print('NATIVE_COMPLETE',r.canon(receipt),flush=True)
