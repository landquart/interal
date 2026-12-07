"""Independent audit of full SQLite differences and exact rank arithmetic."""
import argparse,collections,contextlib,gzip,itertools,json,math,shutil,sqlite3,tempfile
from pathlib import Path
from apply_de_pon_routes import apply,build,sha_file

ROOT=Path(__file__).resolve().parent.parent
OLD='stage643:model:pon:de:prefix:together:con'
MOVES={
 'Hauptkomponente\tnoun':('stage643:model:pon:de:latin-pivot:componens',66.74138528493583,2.492680446479103),
 'Komponistin\tnoun':('stage643:model:pon:de:german-pivot:komponist',67.06625264734653,6.440756224644503)}
MODELS={OLD,*[x[0] for x in MOVES.values()]}
RANK={'stage643_model_rank','stage643_working_rank'}
POOL='stage643_current_recorded_pool'

def ck(cond,msg):
    if not cond:raise AssertionError(msg)

def audit(a,b):
    visited=0; diffs=collections.Counter()
    schema='select name,sql from sqlite_schema order by type,name'
    ck(a.execute(schema).fetchall()==b.execute(schema).fetchall(),'schema changed')
    for tbl, in a.execute("select name from sqlite_schema where type='table' and name not like 'sqlite_%' order by name"):
        layout=a.execute(f'pragma table_info("{tbl}")').fetchall()
        cols=[r[1] for r in layout];pk=sorted((r[5],r[1]) for r in layout if r[5]);order=','.join(f'"{c}"' for _,c in pk) or 'rowid'
        q=f'select * from "{tbl}" order by {order}'
        for x,y in itertools.zip_longest(a.execute(q),b.execute(q)):
            visited+=1
            if x==y:continue
            ck(tbl in RANK|{POOL} and x and y,('changed unrelated table/count',tbl))
            k=cols.index('model')
            ck(x[k]==y[k] and x[k] in MODELS and [c for c,u,v in zip(cols,x,y) if u!=v]==['payload'],('changed unrelated field',tbl))
            diffs[tbl]+=1
    ck(diffs=={**dict.fromkeys(RANK,3),POOL:6},diffs)
    mirrors={}
    for t in sorted(RANK):
        tops={}; totals=[collections.Counter(),collections.Counter()]
        for m in sorted(MODELS):
            ranks=[json.loads(db.execute(f'select payload from {t} where model=?',(m,)).fetchone()[0]) for db in (a,b)]
            pools=[json.loads(db.execute(f'select payload from {POOL} where rank_table=? and model=?',(t,m)).fetchone()[0]) for db in (a,b)]
            for rank,pool in zip(ranks,pools):
                ck(not rank['coverage_complete'] and not rank['global_certified'] and not pool['coverage_complete'] and not pool['global_certified'] and pool['strict_recorded_representative'] is None and rank['strict_representative_within_documented_and_recorded_residual_pool'] is None,'unwarranted certification')
                ck(rank['current_recorded_pool_status']==pool['status']=='coverage_recheck_required' and rank['new_or_changed_model_competitor_coverage_requires_recheck'],'lost explicit coverage block')
                ck(rank['open_external_competitors']==[r[1:3] for r in pool['recorded_competitors']],'legacy/current order mismatch')
                ck(rank['documented_representative']==pool['documented_representative'] and rank['possible_documented_representatives']==pool['possible_documented_representatives'],'rank/pool candidate mismatch')
                bound=pool['representative_F_lower'];ck(math.isfinite(bound) and bound==rank['frequency_bounds'][0],'candidate bound changed')
                ck(pool['unbounded_or_overlapping_recorded_competitors']==[r for r in pool['recorded_competitors'] if not isinstance(r[3],(int,float)) or not r[3]<bound],'wrong strict ordering, equality must remain open')
            for i,pool in enumerate(pools):totals[i].update(tuple(row) for row in pool['recorded_competitors'])
            p0,p1=pools
            keep=p0['recorded_competitors']
            expected=[r for r in keep if r[1] not in MOVES] if m==OLD else keep+[['external',w,legacy,now] for w,(dest,legacy,now) in MOVES.items() if dest==m]
            ck(p1['recorded_competitors']==expected,(m,'wrong declared routing or cap'))
            ck({k:v for k,v in p0.items() if k not in ('recorded_competitors','unbounded_or_overlapping_recorded_competitors')}=={k:v for k,v in p1.items() if k not in ('recorded_competitors','unbounded_or_overlapping_recorded_competitors')},'changed immutable pool content')
            ck({k:v for k,v in ranks[0].items() if k!='open_external_competitors'}=={k:v for k,v in ranks[1].items() if k!='open_external_competitors'},'changed immutable ranking content')
            tops[m]=(p1,ranks[1])
        ck(totals[0]==totals[1] and sum(totals[0].values())==4,'original evidence/cap conservation violated')
        mirrors[t]=tops
    ck(len(set(json.dumps(m,sort_keys=True) for m in mirrors.values()))==1,'mirrors differ')
    return dict(rows_checked=visited,changed_rows=dict(diffs),routes_conserved=True,strict_delta=0,global_delta=0)

def rd(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def run(lane,version):
    live=ROOT/f'live-v{version}'
    pin=json.loads((live/f'{lane}.repeat1.json').read_text())['output_sha256']
    with tempfile.TemporaryDirectory(prefix='643-de-pon-two-',dir='/dev/shm') as path:
        root=Path(path);base=root/'base.sqlite';out=root/'out.sqlite'
        with gzip.open(live/f'{lane}.sqlite.gz','rb') as s,base.open('wb') as t:shutil.copyfileobj(s,t)
        first=build(base,pin,lane,out);ck(first['rows_changed']==12,'wrong write count');out.unlink()
        second=build(base,pin,lane,out);ck(second==first,'byte nondeterminism')
        with contextlib.closing(rd(base)) as a,contextlib.closing(rd(out)) as b:proof=audit(a,b)
        with contextlib.closing(sqlite3.connect(out)) as b:
            ck(apply(b,lane)['already_applied'],'non-idempotence')
            ck(sha_file(out)==second['out_sha256'],'idempotence changed bytes')
            b.execute(f'update {POOL} set payload=? where rank_table=? and model=?',('{}','stage643_model_rank',OLD))
            n=b.total_changes
            try:apply(b,lane)
            except ValueError:pass
            else:raise AssertionError('tampered/mixed revision accepted')
            ck(b.total_changes==n,'tampered input received writes');b.rollback()
        return dict(version=version,**first,audit=proof,repeat_identical=True,mixed_or_tampered_refused_without_writes=True)

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('lane',choices=('less','cond'));a.add_argument('--version',default='127');p=a.parse_args();print(json.dumps(run(p.lane,p.version),sort_keys=True,indent=2))
