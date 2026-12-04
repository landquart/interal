"""Run four actual, nested *development-only* model joins. No validation labels/scoring."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import file_digest,sha256
from pathlib import Path
from statistics import median
import csv,gzip,json,sqlite3,time

BASE="dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1"
MODEL="f78126a4c955d8df58e81e94c6b59600302129d6b8fa213376b843467c65c7c2"
BLOCK="8ce0074a02948b4d34e2357cf64b2f14803a1394ca19b400bf4ea9adfa75381f"
HEAD="b1d5be4621e9bfa75b416e8572fed89b5585d38a"
LEVELS=(1,5,25,100)
LANG={'de','en','es','fr','it','ru'}
ALLOW={'id','family','language','model_id','split','status','role'}

def auth(action,t,c,db,trigger):
    if action==sqlite3.SQLITE_SELECT or action==sqlite3.SQLITE_READ and db=='main' and t=='archival_diagnostic' and c in ALLOW:return sqlite3.SQLITE_OK
    return sqlite3.SQLITE_DENY

def need(ok,error):
    if not ok: raise ValueError(error)
def digest(b):return sha256(b).hexdigest()
def unpack(p,key):
    b=gzip.decompress(p.read_bytes());need(digest(b)==key,'overlay snapshot drift')
    return list(map(json.loads,b.splitlines()))
def census(base):
    with base.open('rb') as f: need(file_digest(f,'sha256').hexdigest()==BASE,'immutable input drift')
    with sqlite3.connect(base.resolve().as_uri()+'?mode=ro&immutable=1',uri=True) as db:
        db.set_authorizer(auth)
        # Exact closed allowlist; never consume term/gloss/sense/protected metadata.
        return db.execute("""SELECT id,family,language,model_id,status FROM archival_diagnostic
            WHERE split='development' AND role<>'base'
            AND status IN ('derivative_working_only','owner_scope_retained')
            ORDER BY id""").fetchall()

def nested(rows):
    lanes=defaultdict(list); seen=set()
    for r in rows:
        i,f,la,g,s=r
        need(i not in seen and i.startswith('et11:membership:') and f.startswith('et11:family:')
             and g.startswith('et11:model:') and la in LANG and s in ('derivative_working_only','owner_scope_retained'),
             'frame identity/uniqueness drift')
        seen.add(i); lanes[la,s].append((digest(('interal-643-development-pilot-v1\0'+i).encode()),r))
    for group in lanes.values():group.sort()
    old=set()
    for p in LEVELS:
        frame=[r for group in lanes.values() for _,r in group[:(len(group)*p+99)//100]]
        here={r[0] for r in frame}
        need(old <= here and (not old or old<here),'nested frame failed')
        yield p, sorted(frame)
        old=here
    need(old==seen,'100% development frame mismatch')

def load_identity(overlay,rows):
    all_ids={r[0]:(r[1],r[2],r[3]) for r in rows}
    groups={}
    for b in unpack(overlay/'archived-group-blockers.jsonl.gz',BLOCK):
        g=b['old_model']; need(g not in groups and b['not_a_normative_change'],'archival identity drift')
        groups[g]=b['family'],b['language'],b['first_actual_blocker']
    models=defaultdict(set); exact_keys=set()
    for q in unpack(overlay/'working-model-registry.jsonl.gz',MODEL):
        k=q['model']; need(k not in exact_keys and not q['global_representative_certified'],'model gate drift')
        exact_keys.add(k)
        linked=set(q.get('new_documented_scopes',()))
        for candidate in ('working_representative','conditional_representative'):
            if q.get(candidate):linked.add(q[candidate]['scope'])
        for i in linked:
            if i not in all_ids:continue
            f,la,g=all_ids[i]
            need((f,la)==(q['family'],q['language']),'documented scope crosses family or language')
            models[i].add(k)
    need(all(len(v)==1 for v in models.values()),'scope has conflicting models in the development frame')
    return groups,{k:next(iter(v)) for k,v in models.items()}

def join(rows,groups,model):
    counters=Counter(); languages=Counter(); documentary=Counter(); fam=set(); archive=set(); models=set()
    for i,f,la,g,s in rows:
        languages[la]+=1; fam.add(f)
        if g in groups:
            rf,rl,b=groups[g]
            need((f,la)==(rf,rl),'archival scope crosses family or language')
            counters[b]+=1; archive.add(g)
        else:counters['no_archive_bucket_exact_join']+=1
        if i in model:
            models.add(model[i]); documentary[la]+=1
    need(sum(counters.values())==len(rows),'lost development scope')
    return dict(scope_count=len(rows),scope_id_sha256=digest(('\n'.join(r[0] for r in rows)+'\n').encode()),
                scopes_by_language=dict(sorted(languages.items())),unique_families=len(fam),
                exact_archive_bucket_count=len(archive),scopes_by_bucket_first_blocker=dict(sorted(counters.items())),
                exact_documented_model_scopes=sum(documentary.values()),exact_bound_models=len(models),
                exact_documented_scopes_by_language=dict(sorted(documentary.items())))

def run(base,overlay,out,benchmark):
    start=time.perf_counter_ns();rows=census(base);groups,model=load_identity(overlay,rows)
    load_ns=time.perf_counter_ns()-start
    counts={}; timings={}
    for p,frame in nested(rows):
        value=join(frame,groups,model); samples=[]
        for _ in range(7):
            start=time.perf_counter_ns(); second=join(frame,groups,model); samples.append(time.perf_counter_ns()-start)
            need(second==value,'warm join parity failed')
        counts[str(p)]=value; timings[str(p)]={'median_ns':int(median(samples)),'runs':len(samples)}
    receipt=dict(schema='stage643-development-scale-pilot/1',source_head=HEAD,base_sha256=BASE,blocker_raw_sha256=BLOCK,registry_raw_sha256=MODEL,
      input_frame="existing pinned development archival identities; restricted role and status",split='development',nested=True,
      four_join_executions=True,complete_only_for_explicit_development_frame=True,scale=counts,
      exact_model_join_uses_only_explicit_new_bindings_and_recorded_active_or_conditional_candidates=True,
      missing_exact_model_join_does_not_imply_no_documentation=True,
      normative_denominator=None,legacy_source_crosswalk_applied=False,full_dictionary_pipeline_executed=False,
      independent_scores_computed=False,protected_scores_accessed=False,production_changed=False,global_representatives_certified=0)
    out.write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n')
    if benchmark:
        benchmark.write_text(json.dumps(dict(preload_wall_ns=load_ns,warm_exact_join_only=timings,includes_dictionary_pipeline=False,
          wall_times_for_this_host_not_extrapolated=True),sort_keys=True,indent=2)+'\n')

if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    for n in ('base','overlay','out'): p.add_argument('--'+n,required=True,type=Path)
    p.add_argument('--benchmark',type=Path)
    run(**vars(p.parse_args()))
