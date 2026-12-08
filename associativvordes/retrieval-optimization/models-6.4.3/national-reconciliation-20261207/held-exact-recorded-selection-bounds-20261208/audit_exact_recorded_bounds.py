"""Read-only selection-impact triage for the immutable nine held B85 scopes."""
import argparse, gzip, hashlib, json, sqlite3
from pathlib import Path
from contextlib import closing
BASE = '75d75d486a2863f67321bf00cd0094a5e223697a7a7c9910051d0b6a4af1e42b'
QUEUE = '3df0b08a2b54a336a5346ecdc62fb22741f5e264dcbd9922f9555d34403b92de'
def need(yes, msg):
    if not yes: raise ValueError(msg)
def sig(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()
def audit(db,queue):
    need(sig(db)==BASE and sig(queue)==QUEUE, 'unexpected B85 baseline')
    with gzip.open(queue,'rt') as f:
        q=[json.loads(line) for line in f]
    need(len(q)==len({(r['census_key'],tuple(r['source'])) for r in q})==9, 'wrong exact held scope set')
    refs={(r['family'],r['language'],r['reference']) for r in q}
    pools={}
    with closing(sqlite3.connect(db.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)) as c:
        sql="select rank_table,model,payload from stage643_current_recorded_pool where rank_table in ('stage643_model_rank','stage643_working_rank')"
        for table,model,p in c.execute(sql):
            d=json.loads(p)
            for role,ref,untyped,typed in d['recorded_competitors']:
                key=(d['family'],d['language'],ref)
                if role=='external' and key in refs:
                    by_table=pools.setdefault(key,{}).setdefault(model,{})
                    t=(typed, d['representative_F_lower'], d['documented_representative'])
                    need(table not in by_table or by_table[table]==t, 'conflicting duplicate comparison')
                    by_table[table]=t
    out=[]
    for r in q:
        named=[]
        for model,tables in sorted(pools.get((r['family'],r['language'],r['reference']),{}).items()):
            need(len(tables)==2 and len(set(tables.values()))==1, 'recorded rank mirrors disagree')
            upper,lower,incumbent=next(iter(tables.values()))
            named.append(dict(model=model,typed_upper_F=upper, incumbent_lower_F=lower,
                documented_incumbent=incumbent, strict_below=bool(incumbent and lower is not None and upper is not None and upper<lower)))
        state='strict_below_at_all_exact_recorded_comparisons' if named and all(x['strict_below'] for x in named) else ('no_current_exact_recorded_comparison' if not named else 'cannot_prove_dominance_in_recorded_comparison')
        out.append(dict(census_key=r['census_key'],source=r['source'],family=r['family'],reference=r['reference'],status=state,named_recorded_comparisons=named))
    return dict(base_sqlite_sha256=BASE, queue_sha256=QUEUE, held_count=len(out),
        strict_recorded_count=sum(x['status']=='strict_below_at_all_exact_recorded_comparisons' for x in out),
        applies_only_to_exact_lemma_pos_existing_model_comparisons=True,
        assumes_no_new_model_dominance=False, changes_to_memberships_frequency_ranks_or_queue=0, scopes=out)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--db',type=Path,required=True)
    p.add_argument('--queue',type=Path,required=True)
    x=p.parse_args()
    print(json.dumps(audit(x.db,x.queue),ensure_ascii=False,sort_keys=True))
