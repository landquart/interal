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

def compile(c,only_terminal=False,only_routed=False,only_retained=False):
    only_routed=only_routed or only_retained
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
    census_hints=collections.defaultdict(list)
    if only_retained:
        for i,p in c.execute("SELECT id,payload FROM stage643_v181_reconciled_census"):
            for name in set(PAT.findall(p)):census_hints[name].append((i,p))
    tables=("residual","direct_model_review","direct_preferred_model") if only_retained else (
        "stage643_v181_reconciled_census","residual","direct_model_review","direct_preferred_model")
    for tab in tables:
        for p, in c.execute(f"SELECT payload FROM {tab}"):residual_hints.update(PAT.findall(p))
    model={m:(h(p),json.loads(p)) for m,p in c.execute("SELECT id,payload FROM model")}
    secondary={}
    if only_terminal or only_routed:
        for t in ("stage643_archive_head_disposition","stage643_archive_POS_disposition"):
            secondary[t]={(k,m):(h(p),json.loads(p)) for k,m,p in c.execute(f"SELECT rank_table,model,payload FROM {t}")}
    docs=collections.defaultdict(list)
    if only_routed:
        for i,p in c.execute("SELECT id,payload FROM stage643_v181_reconciled_census"):
            v=json.loads(p)
            docs[v["reference"]].append((i,h(p),v))
    counts=collections.Counter()
    proofs=[]
    for child in sorted(origins):
        if child.split(":")[3] not in {"en","de","ru"}:continue
        parents=origins[child]
        if len(parents)!=1 or child in ev or any(child in a[t] for t in RANKS):
            counts["multiple_or_preexisting_origins"]+=1;continue
        old,=parents
        terminal=only_terminal or (only_routed and not ev[old][-1][2]["legacy_model_survives"])
        if terminal and (ev[old][-1][2]["legacy_model_survives"] or old in model
                              or bind.get(old) or any(old in r[t] or old in q[t] for t in RANKS)):
            counts["not_a_fully_archived_parent"]+=1;continue
        if child in residual_hints:
            counts["typed_or_possible_residual"]+=1;continue
        def archive_eligible(t):
            if old not in a[t]:return False
            v=a[t][old][1]
            rows=v["recorded_competitors"]
            if only_routed:
                return bool(rows) and all(z[0]=="external" for z in rows) and len({z[1] for z in rows})==len(rows)
            return not rows and not v["recorded_competitor_blockers"]
        if not all(archive_eligible(t) for t in RANKS):
            counts["predecessor_archive_not_explicitly_empty"]+=1;continue
        if child not in model or (not terminal and old not in model) or any(child not in r[t] or child not in q[t] for t in RANKS):
            counts["missing_two_projection_rows"]+=1;continue
        mh,mp=model[child]
        if (mp.get("historical_superseded_model")!=old or mp.get("conditional_representative") is not None
            or mp.get("unassigned_intake_competitors") not in ([], "[]")
            or mp.get("proof",{}).get("open_competitors")):
            counts["child_model_does_not_close_recorded_route"]+=1;continue
        route={};ident={}; previous=None
        revisions=[]
        good=True
        archive_views={}
        exact_moves={}
        for rev,digest,d in ev[old]:
            src=d["original_admitted_binding_locks"];rt=d["exact_scope_routing"]
            retained=d["legacy_model_survives"]
            flag=d["archived_original_competitors_require_scope_routing"]
            survives_ok=((retained==(old in rt.values()) and flag== (not retained)
                         and (retained or rev==ev[old][-1][0])) if terminal else retained and not flag)
            if (d["authority"]!="user_direct_correction" or not survives_ok
                or d["comparator_arrays_copied_to_children"]
                or d["suspended_scope_locks_kept_on_legacy"] or not d["no_historical_membership_or_frequency_mutation"]
                or src.keys()!=rt.keys() or (previous is not None and set(src)!=previous)):
                good=False;break
            historical={z["lexeme"] for z in src.values()}
            if previous is None and not all(historical=={v["lexeme"] for v in a[t][old][1]["documented_candidates"]} for t in RANKS):
                good=False;break
            if terminal and previous is None:
                for tab,parts in secondary.items():
                    archive_views[tab]={}
                    for t in RANKS:
                        d0=parts.get((t,old))
                        if d0 is None:
                            good=False;break
                        digest0,z=d0
                        keys=lambda seq:sorted(tuple(b[:2]) for b in seq)
                        past=a[t][old][1]["recorded_competitors"]
                        if (keys(z["recorded_competitors"])!=keys(past)
                            or not set(keys(z["unbounded_or_overlapping_recorded_competitors"]))<=set(keys(past))
                            or not set(z["possible_documented_representatives"])<=historical
                            or not {u["lexeme"] for u in z["unresolved_documented_source_intervals"]}<=historical):
                            good=False;break
                        archive_views[tab][t]=digest0
                    if not good:break
            if not good:break
            if terminal:
                moving={sc:new for sc,new in rt.items() if new!=old}
                if moving.keys()!=d["exact_owner_rows"].keys():
                    good=False;break
                for sc,new in moving.items():
                    raw=c.execute("""SELECT payload FROM stage643_owner_postroot_batch_scope_route_history
                        WHERE revision=? AND scope=? AND legacy_model=? AND child_model=?""",(rev,sc,old,new)).fetchall()
                    if len(raw)!=1:
                        good=False;break
                    route_row=json.loads(raw[0][0]); owner_row=d["exact_owner_rows"][sc]
                    if (route_row.get("exact_owner_row",route_row)!=owner_row
                        or route_row.get("original_membership_payload")!=d["original_membership_payloads"][sc]
                        or route_row.get("packet_sha256")!=d["packet_sha256"]
                        or route_row.get("revision")!=rev):
                        good=False;break
                    exact_moves[sc]=[rev,h(raw[0][0])]
            if not good:break
            for t in RANKS:
                oldr,oldpool=map(json.loads,d["original_rank"][t])
                allowed=a[t][old][1]["recorded_competitors"] if only_routed else []
                compares=sorted((z[1],z[2]) for z in allowed)
                if (sorted(map(tuple,oldpool["recorded_competitors"]))!=sorted(map(tuple,allowed))
                    or oldr["open_internal_competitors"]
                    or sorted(map(tuple,oldr["open_external_competitors"]))!=compares or oldr["open_prior_competitors"]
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
        routed={}
        for t in RANKS:
            if only_routed:
                paths=[]
                for b in a[t][old][1]["recorded_competitors"]:
                    name=b[1]
                    matches=docs[name]
                    if len(matches)!=1:break
                    origin,digest,z=matches[0]
                    dest=z.get("v181_whole_typed_model") or z.get("whole_typed_model")
                    if ((dest==child and not only_retained) or dest not in route.values() or dest not in q[t]
                        or not z["slots"] or z.get("supplementary_slots") or z["source_articles"]!=1
                        or not all(v["model"]==dest and v["status"]=="documented_formation_admission_separate"
                                   and not v["holds"] and not v["form_of"] and not v["alt_of"] and v["source"]
                                   and any(u["model"]==dest for u in v["proofs"]) for v in z["slots"])):
                        break
                    retained=[v for v in q[t][dest]["recorded_competitors"] if v[:3]==b[:3]]
                    if len(retained)!=1:break
                    paths.append(dict(original=b,retained=retained[0],typed_model=dest,
                                      exact_document=origin,exact_document_sha256=digest))
                if len(paths)!=len(a[t][old][1]["recorded_competitors"]):break
                routed[t]=paths
            rank=r[t][child];pool=q[t][child]
            if only_retained:
                own=[b for b in routed[t] if b["typed_model"]==child]
                required=[b["retained"] for b in own]
                expected_docs={x["exact_document"]:x["exact_document_sha256"] for x in own}
                actual_docs={i:h(p) for i,p in census_hints[child]}
                if (not own or sorted(map(tuple,required))!=sorted(map(tuple,pool["recorded_competitors"]))
                    or expected_docs!=actual_docs):
                    break
                expected_external=sorted((x[1],x[2]) for x in required)
            else:
                required=[]
                expected_external=[]
            if (not rank[FLAG] or rank[STRICT] is not None or not pool["status"]=="coverage_recheck_required"
                or pool["strict_recorded_representative"] is not None
                or sorted(map(tuple,pool["recorded_competitors"]))!=sorted(map(tuple,required))
                or pool["unbounded_or_overlapping_recorded_competitors"]
                or rank["open_internal_competitors"] or sorted(map(tuple,rank["open_external_competitors"]))!=expected_external
                or rank["open_prior_competitors"]):
                break
            ds={x["lexeme"]:x["F"] for x in rank["documented_candidates"]}
            if set(ds)!={z[0] for z in expected.values()} or len(ds)!=len(rank["documented_candidates"]):break
            F,poss,w=documented(ds)
            if (not w or w!=rank["documented_representative"] or w!=pool["documented_representative"]
                or F!=rank["frequency_bounds"] or poss!=pool["possible_documented_representatives"]
                or F[0]!=pool["representative_F_lower"] or not all(x[-1]<F[0] for x in required)):
                break
            ranks[t]=dict(archive=a[t][old][0],winner=w,F=F,admitted_count=len(ds),competitor_count=len(required))
        if len(ranks)!=len(RANKS):
            counts["rank_not_strict_or_not_reconcilable"]+=1;continue
        record=dict(model=child,predecessor=old,model_payload_sha256=mh,revisions=revisions,
                    exact_scopes={k:list(v) for k,v in sorted(expected.items())},ranks=ranks)
        if terminal:
            record.update(archived_views=archive_views,exact_moves=exact_moves,predecessor_terminal=True)
        if only_routed:
            record["recorded_opponent_routes"]=routed
        proofs.append(record)
        counts["validated"]+=1
    return dict(models=proofs,filter_counts=dict(sorted(counts.items())),global_certified=False)

if __name__=="__main__":
    with ro(Path(sys.argv[1])) as db:y=compile(db,only_terminal="--terminal" in sys.argv[3:],only_routed="--routed" in sys.argv[3:],only_retained="--retained" in sys.argv[3:])
    Path(sys.argv[2]).write_text(json.dumps(y,ensure_ascii=False,indent=2,sort_keys=True)+"\n")
    print(y["filter_counts"])
