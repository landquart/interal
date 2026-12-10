"""Audit closed *recorded* predecessor rosters under exact owner partitions.

A new child with an empty current pool alone does not qualify. Its one
documented predecessor must have no recorded opponents in either archived
projection or any owner-event input. Current typed, residual and model rows
must independently agree. Nothing here certifies global inventory coverage.
"""
import collections,hashlib,json,re,sys
from pathlib import Path
import sqlite3

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from apply_bounds import RANKS,documented,need
EVENT="stage643_owner_postroot_batch_model_split_history"
ARCH="stage643_original_cap_model_disposition"
POOL="stage643_current_recorded_pool"
FLAG="new_or_changed_model_competitor_coverage_requires_recheck"
STRICT="strict_representative_within_documented_and_recorded_residual_pool"
GOOD="unique_in_documented_and_current_recorded_pool"
PAT=re.compile(r'"(stage643:model:[^"\\]+)"')

def ro(f):
    return sqlite3.connect(f.resolve().as_uri()+"?mode=ro&immutable=1",uri=True)

def h(s):return hashlib.sha256(s.encode()).hexdigest()

def compile(c):
    ev=collections.defaultdict(list); origins=collections.defaultdict(set)
    for old,v,p in c.execute(f"SELECT legacy_model,revision,payload FROM {EVENT} ORDER BY legacy_model,revision"):
        d=json.loads(p); ev[old].append((v,h(p),d))
        for sc,new in d["exact_scope_routing"].items():
            if new!=old:origins[new].add(old)
    bind=collections.defaultdict(dict)
    for m,s,l,e,w in c.execute("""SELECT b.model_id,m.id,m.lexeme_id,m.sense_id,i.word
        FROM binding b JOIN membership m ON b.membership_id=m.id JOIN lexical_identity i ON m.lexeme_id=i.id"""):
        bind[m][s]=(l,e,w)
    a={t:{} for t in RANKS};r={t:{} for t in RANKS};q={t:{} for t in RANKS}
    for t,m,p in c.execute(f"SELECT rank_table,model,payload FROM {ARCH}"):a[t][m]=(h(p),json.loads(p))
    for t,m,p in c.execute(f"SELECT rank_table,model,payload FROM {POOL}"):q[t][m]=json.loads(p)
    for t in RANKS:
        for m,p in c.execute(f"SELECT model,payload FROM {t}"):
            r[t][m]=json.loads(p)
    # Reject any explicit residual candidate reference to the proposed new child,
    # including unresolved alternate model fields in a slot or scope.
    residual_hints=set()
    for tab in ("stage643_v181_reconciled_census","residual","direct_model_review","direct_preferred_model"):
        for p, in c.execute(f"SELECT payload FROM {tab}"):residual_hints.update(PAT.findall(p))
    model={m:(h(p),json.loads(p)) for m,p in c.execute("SELECT id,payload FROM model")}
    counts=collections.Counter()
    proofs=[]
    for child in sorted(origins):
        if child.split(":")[3] not in {"en","de","ru"}:continue
        parents=origins[child]
        if len(parents)!=1 or child in ev or any(child in a[t] for t in RANKS):
            counts["multiple_or_preexisting_origins"]+=1;continue
        old,=parents
        if child in residual_hints:
            counts["typed_or_possible_residual"]+=1;continue
        if not all(old in a[t] and not a[t][old][1]["recorded_competitors"]
                   and not a[t][old][1]["recorded_competitor_blockers"] for t in RANKS):
            counts["predecessor_archive_not_explicitly_empty"]+=1;continue
        if child not in model or old not in model or any(child not in r[t] or child not in q[t] for t in RANKS):
            counts["missing_two_projection_rows"]+=1;continue
        mh,mp=model[child]
        if (mp.get("historical_superseded_model")!=old or mp.get("conditional_representative") is not None
            or mp.get("unassigned_intake_competitors") not in ([], "[]")
            or mp.get("proof",{}).get("open_competitors")):
            counts["child_model_does_not_close_recorded_route"]+=1;continue
        route={};ident={}; previous=None
        revisions=[]
        good=True
        for rev,digest,d in ev[old]:
            src=d["original_admitted_binding_locks"];rt=d["exact_scope_routing"]
            if (d["authority"]!="user_direct_correction" or not d["legacy_model_survives"]
                or d["archived_original_competitors_require_scope_routing"] or d["comparator_arrays_copied_to_children"]
                or d["suspended_scope_locks_kept_on_legacy"] or not d["no_historical_membership_or_frequency_mutation"]
                or src.keys()!=rt.keys() or (previous is not None and set(src)!=previous)):
                good=False;break
            historical={z["lexeme"] for z in src.values()}
            if previous is None and not all(historical=={v["lexeme"] for v in a[t][old][1]["documented_candidates"]} for t in RANKS):
                good=False;break
            for t in RANKS:
                oldr,oldpool=map(json.loads,d["original_rank"][t])
                if (oldpool["recorded_competitors"] or oldr["open_internal_competitors"]
                    or oldr["open_external_competitors"] or oldr["open_prior_competitors"]
                    or {x["lexeme"] for x in oldr["documented_candidates"]}!=historical):
                    good=False;break
            if not good:break
            for s,z in src.items():
                key=(z["lexeme"],z["sense"],z["word"])
                if (s in ident and ident[s]!=key) or z["scope"]!=s:
                    good=False;break
                ident[s]=key
            if not good:break
            route.update(rt)
            previous={s for s,n in rt.items() if n==old}
            revisions.append([rev,digest])
        if not good or not all(bind[n].get(s)==ident[s] for s,n in route.items()):
            counts["owner_archive_or_current_identity_drift"]+=1;continue
        expected={s:ident[s] for s,n in route.items() if n==child}
        if (not expected or expected!=bind[child]
            or {(s,z["lexeme"],e,z["word"]) for z in mp["candidates"] for s,e in zip(z["scopes"],z["senses"],strict=True)}
            !={(s,*v) for s,v in expected.items()}):
            counts["child_admitted_scope_partition_drift"]+=1;continue
        ranks={}
        for t in RANKS:
            rank=r[t][child];pool=q[t][child]
            if (not rank[FLAG] or rank[STRICT] is not None or not pool["status"]=="coverage_recheck_required"
                or pool["strict_recorded_representative"] is not None or pool["recorded_competitors"]
                or pool["unbounded_or_overlapping_recorded_competitors"]
                or rank["open_internal_competitors"] or rank["open_external_competitors"] or rank["open_prior_competitors"]):
                break
            ds={x["lexeme"]:x["F"] for x in rank["documented_candidates"]}
            if set(ds)!={z[0] for z in expected.values()} or len(ds)!=len(rank["documented_candidates"]):break
            F,poss,w=documented(ds)
            if (not w or w!=rank["documented_representative"] or w!=pool["documented_representative"]
                or F!=rank["frequency_bounds"] or poss!=pool["possible_documented_representatives"]
                or F[0]!=pool["representative_F_lower"]):
                break
            ranks[t]=dict(archive=a[t][old][0],winner=w,F=F,admitted_count=len(ds),competitor_count=0)
        if len(ranks)!=len(RANKS):
            counts["rank_not_strict_or_not_reconcilable"]+=1;continue
        proofs.append(dict(model=child,predecessor=old,model_payload_sha256=mh,revisions=revisions,
                           exact_scopes={k:list(v) for k,v in sorted(expected.items())},ranks=ranks))
        counts["validated"]+=1
    return dict(models=proofs,filter_counts=dict(sorted(counts.items())),global_certified=False)

if __name__=="__main__":
    with ro(Path(sys.argv[1])) as db:y=compile(db)
    Path(sys.argv[2]).write_text(json.dumps(y,ensure_ascii=False,indent=2,sort_keys=True)+"\n")
    print(y["filter_counts"])
