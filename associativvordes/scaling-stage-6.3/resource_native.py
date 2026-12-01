#!/usr/bin/env python3
"""Resource-bounded, resumable execution of the unchanged stage62 native graph.
Exact previous 5% IDs and source rows, no linguistic promotions.
"""
import argparse, collections, concurrent.futures as cf, hashlib, json, os, resource, shutil, sqlite3, sys, time
from pathlib import Path
from concurrent.futures.process import BrokenProcessPool
import multiprocessing as mp
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'scaling-stage-6.2'))
import native_compact as n

PFX={1:(2197,'2a237ef5206e90e96e0b8be6124261a6c7db4914a90fd8d5c1b27c5f9965e6c0'),5:(10981,'8f7f626837894fc9ddc2546f22ceac8b2f4c618376998bf02dc5934f2ad5ac0e'),25:(54905,'5095e1ee54276f173dda1b4132b17b11ab395ec349bd8fb823a74cf4a9d8b9de'),100:(219619,'c3b4095452183a79deff2f88230f3593728764fa0b455f340a38e0dd6d5e23d5')}
EXPECTED={1:(9442,15041),5:(42412,69333),25:(219922,357218)}
def need(b,m):
    if not b: raise ValueError(m)
def canon(x):return n.canon(x)
def sha(p):return n.sha(p)
def atom(p,x):
    tmp=p.with_suffix(p.suffix+'.tmp')
    with tmp.open('w') as f:f.write(canon(x)+'\n');f.flush();os.fsync(f.fileno())
    os.replace(tmp,p)
def selected(frame,pct):
    with n.ro(frame) as d:
        rows=d.execute('select id,priority from historical_anchor order by priority,id').fetchall()
    need(len(rows)==219619 and all(hashlib.sha256(('interal-61-native-v1:'+i).encode()).hexdigest()==h for i,h in rows),'anchor identity')
    for p,(k,h) in PFX.items():
        need(hashlib.sha256('\n'.join(i for i,_ in rows[:k]).encode()).hexdigest()==h,'prefix '+str(p))
    return [i for i,_ in rows[:PFX[pct][0]]]
def frame_from(prior,frame):
    if frame.exists():
        selected(frame,100);return
    frame.parent.mkdir(exist_ok=True,parents=True)
    with n.ro(prior) as p,sqlite3.connect(frame) as d:
        need(p.execute('pragma integrity_check').fetchone()==('ok',),'prior integrity')
        d.execute('create table historical_anchor(id text primary key,language text,form text,gloss text,priority text,selected integer,screen_state text)')
        d.executemany('insert into historical_anchor values (?,?,?,?,?,?,?)',((i,l,w,g,h,s,'target_gloss_present_type_unassessed' if g.strip() else 'target_gloss_unresolved') for i,l,w,g,h,s in p.execute('select * from anchor order by id')))
    selected(frame,100)
def memory():
    m={line.split(':',1)[0]:int(line.split()[1])*1024 for line in Path('/proc/meminfo').read_text().splitlines() if line.startswith(('MemAvailable:','MemTotal:'))}
    try:
        cap=Path('/sys/fs/cgroup/memory.max').read_text().strip()
        current=int(Path('/sys/fs/cgroup/memory.current').read_text())
        if cap!='max':m['MemAvailable']=min(m['MemAvailable'],max(0,int(cap)-current));m['MemTotal']=min(m['MemTotal'],int(cap))
    except OSError:pass
    return m
def limits(path,min_free,min_memory):
    free=shutil.disk_usage(path).free;m=memory()
    if free<min_free or m['MemAvailable']<min_memory:
        raise RuntimeError('resource pause: durable checkpoint retained; disk=%s memory=%s'%(free,m))
    return free,m
def batch_worker(ids,crash):
    if crash:os._exit(73)
    return n.chunk(ids)
def setup(path,identity):
    d=sqlite3.connect(path);d.execute('pragma cache_size=-32768');d.execute('pragma synchronous=FULL')
    d.executescript('''create table if not exists meta(k text primary key,v text);
    create table if not exists candidate(anchor text,native_id text,language text,form text,gloss text,source_line integer,primary key(anchor,native_id)) without rowid;
    create table if not exists evidence(anchor text,line integer,parent text,child text,kind text,raw_parent text,primary key(anchor,line,parent)) without rowid;
    create table if not exists completed(anchor text primary key,digest text);''')
    old=d.execute("select v from meta where k='identity'").fetchone()
    need(old is None or old==(identity,),'checkpoint lock')
    d.execute("insert or ignore into meta values ('identity',?)",(identity,));d.commit()
    return d
def import_prior(d,prior,allowed):
    need(not d.execute('select 1 from completed limit 1').fetchone(),'prior into nonempty')
    with n.ro(prior) as p,d:
        old={i for i, in p.execute('select anchor from completed')}
        need(old==set(allowed[:len(old)]) and len(old)==10981,'prior prefix')
        for a in sorted(old):
            c=p.execute('select * from candidate where anchor=? order by anchor,native_id',(a,)).fetchall()
            e=p.execute('select * from evidence where anchor=? order by anchor,line,parent',(a,)).fetchall()
            # Old archive has no unit digest; independently compute from exact pinned graph.
            expected=n.compute(a)
            need((c,e)==(expected[1],expected[2]),'prior source regression '+a)
            d.executemany('insert into candidate values (?,?,?,?,?,?)',c);d.executemany('insert into evidence values (?,?,?,?,?,?)',e);d.execute('insert into completed values (?,?)',(a,expected[3]))
def execute(sources,frame,cache,out,pct=25,workers=4,prior=None,reverse=False,crash=False,min_free=512*1024**2,min_memory=128*1024**2):
    out.mkdir(exist_ok=True,parents=True);start=time.monotonic();allowed=selected(frame,pct)
    # The restored frame is a verified logical projection from the original anchor artifact,
    # not a replacement source or a new selection.
    n.FRAME=sha(frame);r=n.build_cache(sources,frame,cache);n.initialize(sources,cache,r)
    ident=canon({'graph':r['identity'],'scheduler':sha(Path(__file__)),'scope':'native source proposals'})
    d=setup(out/'native.sqlite',ident)
    if prior and not d.execute('select 1 from completed limit 1').fetchone():import_prior(d,prior,allowed)
    verified=n.verify_completed(d);need(set(verified)<=set(allowed),'unsafe shrink')
    todo=collections.deque(a for a in (reversed(allowed) if reverse else allowed) if a not in verified)
    initial=len(verified);total=len(allowed);committed=initial;pending={};batch=128;max_pending=0;max_rows=0;resource_samples=[];next_crash=False;process_start=time.monotonic();failure=None
    log=out/'progress.jsonl'
    def event(x):
        with log.open('a') as f:f.write(canon(x)+'\n');f.flush();os.fsync(f.fileno())
    event({'event':'start','pct':pct,'committed':committed,'queued':len(todo),'workers':workers})
    pool=cf.ProcessPoolExecutor(max_workers=workers,mp_context=mp.get_context('fork'))
    try:
        while todo or pending:
            free,m=limits(out,min_free,min_memory);resource_samples.append((free,m['MemAvailable']))
            while todo and len(pending)<workers*2:
                ids=[todo.popleft() for _ in range(min(batch,len(todo)))]
                # Deliberately crash a real worker after at least one new transaction.
                inject=crash and committed>initial and not next_crash
                if inject:next_crash=True
                f=pool.submit(batch_worker,ids,inject);pending[f]=ids;max_pending=max(max_pending,len(pending))
                if inject:break
            done,_=cf.wait(pending,return_when=cf.FIRST_COMPLETED)
            for future in sorted(done,key=lambda f:pending[f][0]):
                ids=pending.pop(future);rows=future.result()
                need([x[0] for x in rows]==ids,'worker missing task')
                with d:
                    for a,c,e,h in rows:
                        need(n.digest([c,e])==h,'worker digest')
                        d.executemany('insert into candidate values (?,?,?,?,?,?)',c)
                        d.executemany('insert into evidence values (?,?,?,?,?,?)',e)
                        d.execute('insert into completed values (?,?)',(a,h))
                committed+=len(ids);returned=sum(len(x[1])+len(x[2]) for x in rows);max_rows=max(max_rows,returned)
                # Adapt scheduling only; never change search coverage or drop an anchor.
                if returned>20000 or m['MemAvailable']<4*min_memory:batch=max(1,batch//2)
                elif returned<5000 and m['MemAvailable']>8*min_memory:batch=min(256,batch+16)
                if committed//2000!=(committed-len(ids))//2000 or committed==total:
                    event({'event':'progress','committed':committed,'pending':total-committed,'inflight_batches':len(pending),'batch':batch,'free_bytes':free,'available_memory_bytes':m['MemAvailable'],'seconds':time.monotonic()-start})
    except BaseException as e:
        failure=type(e).__name__+': '+str(e);event({'event':'paused','reason':failure,'committed':committed,'pending':total-committed})
        raise
    finally:
        pool.shutdown(wait=True,cancel_futures=True);d.close()
    with n.ro(out/'native.sqlite') as d:
        done=n.verify_completed(d);need(set(done)==set(allowed),'missing anchors')
        need(d.execute('pragma integrity_check').fetchone()==('ok',),'integrity')
        counts={t:d.execute('select count(*) from '+t).fetchone()[0] for t in ('completed','candidate','evidence')}
        if pct in EXPECTED:need((counts['candidate'],counts['evidence'])==EXPECTED[pct],'prior measured native totals')
        bylang=dict(d.execute('select language,count(*) from candidate group by language'))
        sizes=sorted(dict(d.execute('select anchor,count(*) from candidate group by anchor')).get(a,0) for a in allowed) if False else None
        dist=dict(d.execute('select anchor,count(*) from candidate group by anchor'));sizes=sorted(dist.get(a,0) for a in allowed)
    report={'schema':'stage63-native-bounded/1','pct':pct,'counts':counts,'initial_completed':initial,'new_completed':total-initial,'pending':0,'workers':workers,'max_inflight_batches':max_pending,'queue_limit':workers*2,'max_returned_rows_one_batch':max_rows,'max_batch':256,'wall_seconds':time.monotonic()-start,'processing_seconds':time.monotonic()-process_start,'parent_peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'child_peak_rss_kib':resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,'min_available_memory_bytes':min((x[1] for x in resource_samples),default=None),'min_disk_free_bytes':min((x[0] for x in resource_samples),default=None),'database_bytes':(out/'native.sqlite').stat().st_size,'database_sha256':sha(out/'native.sqlite'),'by_language':bylang,'family_candidate_sizes':{'zero':sizes.count(0),'median':sizes[len(sizes)//2],'p95':sizes[int(.95*(len(sizes)-1))],'p99':sizes[int(.99*(len(sizes)-1))],'max':sizes[-1]},'source_only':True,'new_memberships':0}
    atom(out/'report.json',report);print(canon(report),flush=True);return report
def compare(a,b):
    with n.ro(a) as d:
        d.execute('attach database ? as other',(str(b),))
        for t in ('candidate','evidence','completed'):
            need(not d.execute('select * from main.'+t+' except select * from other.'+t).fetchone() and not d.execute('select * from other.'+t+' except select * from main.'+t).fetchone(),'different '+t)
def experiment(sources,prior,work):
    start=time.monotonic();work.mkdir(exist_ok=True,parents=True);frame=work/'frame.sqlite';cache=work/'cache';frame_from(prior,frame)
    clean=execute(sources,frame,cache,work/'clean25')
    t=time.monotonic();crashed=False
    try:execute(sources,frame,cache,work/'resume25',prior=prior,reverse=True,crash=True)
    except BrokenProcessPool:crashed=True
    need(crashed,'controlled child crash not exercised')
    with n.ro(work/'resume25/native.sqlite') as d:before=len(n.verify_completed(d));need(10981<before<54905,'crash checkpoint')
    fault_seconds=time.monotonic()-t
    resumed=execute(sources,frame,cache,work/'resume25',reverse=True)
    compare(work/'clean25/native.sqlite',work/'resume25/native.sqlite')
    # Deliberate resource-pressure stop, and missing-source lock failure (no rows dropped).
    paused=False
    try:limits(work,shutil.disk_usage(work).total+1,0)
    except RuntimeError:paused=True
    need(paused,'disk pressure guard')
    missing=False
    try:n.build_cache(work/'nonexistent-source',frame,work/'missing-cache')
    except FileNotFoundError:missing=True
    need(missing,'missing-source failure')
    receipt={'schema':'stage63-native-experiment/1','clean25':clean,'resume25':resumed,'crash_checkpoint_units':before,'crash_run_seconds':fault_seconds,'recovery_seconds':resumed['wall_seconds'],'full_vs_incremental_and_reverse_order_equal':True,'resource_pause_test':paused,'missing_source_test':missing,'wall_seconds':time.monotonic()-start}
    atom(work/'native-receipt.json',receipt);print('NATIVE_RESULT '+canon(receipt),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();[p.add_argument(x,type=Path) for x in ('sources','prior','work')];a=p.parse_args();experiment(a.sources,a.prior,a.work)
