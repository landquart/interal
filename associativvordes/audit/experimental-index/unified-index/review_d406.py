"""Read-only assessment of the unified D406 development index. No IPM imputation."""
import collections, hashlib, json, sqlite3, sys
from pathlib import Path

def encode(o):
    return json.dumps(o, ensure_ascii=False, sort_keys=True, separators=(',',':'))

def assess(row, pool):
    candidates = row['documented_candidates']
    bounds = {x['lexeme']: x['F'] for x in candidates}
    assert len(bounds) == len(candidates)
    assert all(0 <= lo <= hi <= 100 for lo,hi in bounds.values())
    floor = max((lo for lo,hi in bounds.values()),default=0)
    possible = sorted(k for k,(_,hi) in bounds.items() if hi >= floor)
    blocked = [c for c in pool['recorded_competitors'] if c[-1] >= floor]
    winner = possible[0] if len(possible)==1 else None
    status = ('empty' if not possible else 'overlap' if winner is None else
              'recheck' if row['new_or_changed_model_competitor_coverage_requires_recheck'] else
              'competitor' if blocked else 'unique_in_pool')
    return dict(possible=possible, documented=winner, status=status,
                strict=winner if status=='unique_in_pool' else None,
                bounds=bounds, retained=blocked)

def test():
    def case(b, caps=(), recheck=False):
        return assess(dict(documented_candidates=[dict(lexeme=i,F=f) for i,f in enumerate(b)],
                      new_or_changed_model_competitor_coverage_requires_recheck=recheck),
                      dict(recorded_competitors=[[v] for v in caps]))
    assert case([])['status']=='empty'
    assert case([(1,2),(2,3)])['possible']==[0,1]
    assert case([(0,100),(99,100)])['strict'] is None
    assert case([(0,1),(2,3)],[2])['status']=='competitor'
    assert case([(0,1),(2,3)],[1.99])['strict']==1
    assert case([(1,1)],[],True)['status']=='recheck'

def run(src,out):
    c=sqlite3.connect(Path(src).resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
    out=Path(out)
    out.mkdir()
    view='stage643_v406_reviewed_scope_formation'
    scope=c.execute(f"""select reference,source_slot,census_id,original_slot from {view}
             where reviewed_scope_status='undecided' order by reference,source_slot,census_id""").fetchall()
    assert len(scope)==21 and len(set((x[2],x[1]) for x in scope))==21
    (out/'open.json').write_text(encode(scope))
    gaps=dict(c.execute("select source_id,count(*) from ipm_lexeme_source where ipm_upper is null group by source_id"))
    assert sum(gaps.values())==116
    assert c.execute("select count(*) from ipm_lexeme_source").fetchone()[0]==56650
    assert c.execute("select count(*) from binding").fetchone()[0]==8188
    stats={}
    for table in ('stage643_model_rank','stage643_working_rank'):
        counts=collections.Counter()
        languages=collections.defaultdict(collections.Counter)
        drift=[]
        with (out/(table+'.jsonl')).open('w') as f:
            for model,p,q in c.execute(f"""select r.model,r.payload,s.payload from {table} r
                    left join stage643_current_recorded_pool s on r.model=s.model and s.rank_table=?
                    order by r.model""",(table,)):
                row,pool=json.loads(p),json.loads(q)
                result=assess(row,pool)
                if (result['possible']!=sorted(row['possible_documented_representatives']) or
                    result['documented']!=row['documented_representative'] or
                    result['strict']!=pool['strict_recorded_representative']):
                    drift.append(model)
                counts[result['status']]+=1
                languages[row['language']][result['status']]+=1
                print(encode(dict(model=model,language=row['language'],global_certified=False,**result)),file=f)
        stats[table]=dict(counts=counts,languages=languages,total=sum(counts.values()),drift=drift)
    assert stats['stage643_model_rank']['total']==4008
    summary=dict(gaps=gaps,scope=len(scope),rank=stats,production_changed=False,approved_A_P=False)
    print(encode(summary),flush=True)
    for x in scope: print(encode(x[:2]+x[3:])[:650])
    assert not any(v['drift'] for v in stats.values())
    (out/'summary.json').write_text(encode(summary))
    with (out/'SHA256SUMS').open('w') as f:
        for path in sorted(out.iterdir()):
            if path.name!='SHA256SUMS':
                print(hashlib.sha256(path.read_bytes()).hexdigest(),path.name,file=f)

if __name__=='__main__':
    test()
    if len(sys.argv)>1: run(*sys.argv[1:])
