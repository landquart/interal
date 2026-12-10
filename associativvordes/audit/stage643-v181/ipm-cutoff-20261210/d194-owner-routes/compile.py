#!/usr/bin/env python3
"""Read-only proof of strict dominance within four frozen successor rosters."""
import argparse, hashlib, json, math, sqlite3
from pathlib import Path
from collections import defaultdict

PREFIX="stage643:model:"
RANKS=("stage643_model_rank","stage643_working_rank")
POOL="stage643_current_recorded_pool"
ARCHIVES=("stage643_original_cap_model_disposition","stage643_archive_head_disposition","stage643_archive_POS_disposition")
EVENT="stage643_owner_postroot_batch_model_split"
HIST=EVENT+"_history"
FLAG="new_or_changed_model_competitor_coverage_requires_recheck"
STRICT="strict_representative_within_documented_and_recorded_residual_pool"
SPECS=(
 ("ag:de:prefix:between:inter",
  (("ag:de:prefix:between:inter:postroot:quality:iv",1578),),
  ("68fdf2fe922508aca96fddac4772b5d3a9ab418845d9702ea5e5a4b53e21cdce",{}),
  (("b03f857fc5057bd6f849451f8f76e10b8e6e66f684b32f2619eb4434b5e1b372","a66ccd18465a8efe242d8b84ad35a6a8fc5f069bf1f5fea7318b048c49ad1611"),
   ("f0cf1d42990ead89419e599739e3fb5d0a013d1598f1e86f9992dbd901ee73d9","0541889a5dc23b2c267654014002ba1759a9e2b4c166dfc1e66f086694381884"),
   ("f0cf1d42990ead89419e599739e3fb5d0a013d1598f1e86f9992dbd901ee73d9","0541889a5dc23b2c267654014002ba1759a9e2b4c166dfc1e66f086694381884")),
  {1578:"ag:de:prefix:between:inter:postroot:quality:iv",1579:"ag:de:prefix:between:inter:postroot:action:tion",1580:"ag:de:prefix:between:inter:postroot:quality:iv"},()),
 ("fin:en:prefix:limit:de",
  (("fin:en:latin-pivot:definitus",4216),),
  ("c772d17b0bd2d54d80416492e774a31d76eb1ca079b734adda75f881fe92401c",{147:"305a24b1b7fcd51273354c025a2f5579ebbd24782c211f27d961840870c01fca",165:"c9037b86d92775e5d0c568ae81f834ee62971e7b024f3a7f06db3e047122c812"}),
  (("cdeeb602c40946fd0f9d20b44008938a23fc5675b9a5bbdb3205cb966efeeb4d","b73922573185300c7580aeca44d3d1dc987b016b1723858bc696479a56bc219f"),
   ("21d05559dab8195d3d50df88fcfcf852d3c95f3b109ed5abc3764ef722f55ebe","73b8693e734e5b2c1bd9a38306e430a280257205d5538334ff12151166d87c1a"),
   ("1c5a79b51324b8b294d0b069cd88e7d395fecee99eef24222cfc9db478384eb6","2743351a44a22c7566338d3db621559b62de42abb15ed4d68ec4a48138f55e2c")),
  {4208:"fin:en:prefix:limit:de",4209:"fin:en:latin-pivot:definitio",4215:"fin:en:latin-pivot:definitivus",4216:"fin:en:latin-pivot:definitus"},(4210,4217)),
 ("fin:de:prefix:limit:de",
  (("fin:de:latin-pivot:definitio",4224),("fin:de:latin-pivot:definitivus",4227)),
  (None,{126:"01047da43476ae86a90624aac175097a31c5b12fe0ef4dbcb79342192e03f36c"}),
  (("75ab5e76c7dc39cb7a7d4b3fe40b2fc7c414af95aaaa2cc76820d7ec8a2fe17c","1017cba2b33467df3a06312d15eb9667b9ce453f46c155524d2ac034d41b7f62"),
   ("32217cd1644fd5a0e1b1f6ea7fabb4b7f0f29124236d13c1fbfe268f35ad9375","127e8b766f108cb97694f4947d3828c0884e101a14db77b68ab85fb62419169d"),
   ("ed6e299c867c19d862a34482d909543d0bab137d039578154feb211e17a1cd68","01378bb985ffb6b5b1065969513c8548623e86869eb6fbf8474ca82763efe9a0")),
  {4223:"fin:de:prefix:limit:de",4224:"fin:de:latin-pivot:definitio",4227:"fin:de:latin-pivot:definitivus"},(4225,))
)
def h(s): return hashlib.sha256(s.encode()).hexdigest()
def need(x,message):
    if not x: raise ValueError(message)
def query(c,q,args=()): return c.execute(q,args).fetchall()
def one(c,q,args):
    v=query(c,q,args); need(len(v)==1,f"not one source row {args}")
    return v[0][0]
def eq(a,b): return abs(a-b)<1e-10
def scope(n):return f"et11:membership:{n}"
def lex(n):return f"et11:lexeme:{n}"
def weighted(profile):
    cats=defaultdict(list)
    for k,v in profile.items(): cats[v['category']].append(v["upper_IPM"])
    weight={"normative":.30,"subtitles":.30,"web":.30,"mixed":.10}
    score=lambda v:100. if v is None else min(100.,100*math.log10(1+v)/math.log10(301))
    return math.fsum(weight[k]/sum(weight[j] for j in cats)*score(None if None in vs else math.fsum(vs)/len(vs)) for k,vs in sorted(cats.items()))

def internal(c,lang,ref):
    roles=query(c,"select kind,lexeme_id from ipm_scope where id=? order by kind",(ref,))
    need(len(roles)==2 and [r[0] for r in roles]==["admitted_unbound","archive"] and roles[0][1]==roles[1][1],"historical internal scope identity drift")
    i=roles[0][1]
    need(not query(c,"select membership_id from binding where membership_id=?",(ref,))
         and not query(c,"select scope from suspended_experimental_binding where scope=?",(ref,)),"internal scope admission drift")
    w,l,F,raw=query(c,"select word,language,F_upper,payload from ipm_lexeme where id=?",(i,))[0]
    p=json.loads(raw)
    need(l==lang and p["word"]==w and not p["conflicts"] and F==p["F"][1],"internal lexical scope conflict")
    rs=query(c,"select x.source_id,s.category,s.sha256,x.ipm_upper,x.state,x.evidence from ipm_lexeme_source x join ipm_source s on s.id=x.source_id where x.lexeme_id=? and x.language=? and x.word=? and s.language=? and s.available=1 order by x.source_id",(i,l,w,l))
    locked={s for s, in query(c,"select id from ipm_source where language=? and available=1",(lang,))}
    need({r[0] for r in rs}==set(p["IPM"])==locked and all(r[3] is not None and r[3]==p["IPM"][r[0]][1] and not json.loads(r[-1])["conflicts"] for r in rs),"incomplete internal source envelope")
    profile={s:{"category":cat,"source_sha256":sha,"upper_IPM":u,"state":state,"evidence_sha256":h(e)} for s,cat,sha,u,state,e in rs}
    need(eq(weighted(profile),F),"internal weighted envelope mismatch")
    return dict(word=w,reference=ref,lexeme=i,roles=roles,ipm_lexeme_sha256=h(raw),sources=profile,upper_F=F)

def compile_db(c):
    out=[]
    for tail,children,event_cfg,archive_cfg,expected_routes,internals in SPECS:
        old=PREFIX+tail; lang=tail.split(":")[1]
        cfg0,hist_pins=event_cfg
        base=query(c,f"select payload from {EVENT} where legacy_model=?",(old,))
        hist=query(c,f"select revision,payload from {HIST} where legacy_model=? order by revision",(old,))
        need((base==[] if cfg0 is None else len(base)==1 and h(base[0][0])==cfg0) and {r:h(p) for r,p in hist}==hist_pins,"event hashes drift")
        events=([("base",base[0][0])] if base else [])+[(str(r),p) for r,p in hist]
        route={}; identities={}; expected={scope(n):PREFIX+m for n,m in expected_routes.items()}
        events_by_rank=defaultdict(list)
        for tag,raw in events:
            d=json.loads(raw); r=d["exact_scope_routing"]; x=d["original_admitted_binding_locks"]
            if route:
                need(set(r)=={s for s,m in route.items() if m==old},"owner event not exact continuation")
            need(d["authority"]=="user_direct_correction" and not d["comparator_arrays_copied_to_children"] and
                not d["suspended_scope_locks_kept_on_legacy"] and d["no_historical_membership_or_frequency_mutation"] and
                d["legacy_model_survives"]==(old in r.values()) and r.keys()==x.keys(),"owner route gates")
            for s,v in x.items():
                ident=(v["lexeme"],v["sense"],v["word"])
                need(v["scope"]==s and identities.get(s,ident)==ident,"owner lexical scope drift")
                identities[s]=ident
            for rt in RANKS:
                rank,pool=map(json.loads,d["original_rank"][rt])
                need(not rank.get("open_prior_competitors") and not rank.get("open_internal_competitors")
                     and sorted(map(tuple,rank["open_external_competitors"]))==sorted((e[1],e[2]) for e in pool["recorded_competitors"] if e[0]=="external")
                     and {z["lexeme"] for z in rank["documented_candidates"]}=={v["lexeme"] for v in x.values()},"event rank drift")
                events_by_rank[rt].extend(map(tuple,pool["recorded_competitors"]))
            route.update(r)
        need(route==expected,"owner route differs from reviewed explicit partition")
        for s,m in route.items():
            current=query(c,"""select b.model_id,m.lexeme_id,m.sense_id,i.word,m.language from binding b join membership m on b.membership_id=m.id
                               join lexical_identity i on i.id=m.lexeme_id where m.id=?""",(s,))
            need(current==[(m,*identities[s],lang)] and query(c,"select 1 from model where id=? and language=?",(m,lang))==[(1,)],"current exact route mismatch")
            need(not query(c,"select 1 from suspended_experimental_binding where scope=?",(s,)),"routed scope suspended")
        if old not in route.values():
            need(not query(c,"select 1 from model where id=?",(old,)) and not query(c,f"select 1 from {POOL} where model=?",(old,)),"terminal predecessor reappeared")
        for ix,rt in enumerate(RANKS):
            ar=[]
            for t,pins in zip(ARCHIVES,archive_cfg,strict=True):
                raw=one(c,f"select payload from {t} where rank_table=? and model=?",(rt,old))
                need(h(raw)==pins[ix],"archived proof hash drift")
                ar.append(json.loads(raw))
            edges=ar[0]["recorded_competitors"]
            need(edges==ar[1]["recorded_competitors"]==ar[2]["recorded_competitors"] and len({(e[0],e[1]) for e in edges})==len(edges) and
                 all(len(e)==4 and e[0] in ("internal","external") and 0<=e[3]<=e[2]<=100 for e in edges),"archive mismatch")
            need({v["lexeme"] for v in ar[0]["documented_candidates"]}=={v[0] for v in identities.values()},"archived documented cohort drift")
            need(set(events_by_rank[rt])=={tuple(e) for e in edges if e[0]=="external"} and
                 {e[1] for e in edges if e[0]=="internal"}=={scope(n) for n in internals},"external or internal census drift")
            caps=[]
            for e in edges:
                if e[0]=="internal":
                    pr=internal(c,lang,e[1]);cap=min(pr["upper_F"],e[-1])
                    caps.append(dict(edge=e,kind="exact_live_internal_lexical_envelope_no_admission",proof=pr,maximum_F=cap))
                else:
                    caps.append(dict(edge=e,kind="matched_pinned_original_cap_and_head_and_pos_dispositions_and_historical_owner_event",maximum_F=e[-1]))
            for tail2,n in children:
                m=PREFIX+tail2; w=lex(n)
                for t in ("residual","direct_model_review","direct_preferred_model","stage643_v181_reconciled_census"):
                    need(not query(c,f"select 1 from {t} where instr(payload,?)>0 limit 1",('"'+m+'"',)),"separate held scope requires disposition")
                need(not query(c,"select 1 from suspended_experimental_binding where model_id=?",(m,)),"child has suspended scope")
                model=json.loads(one(c,"select payload from model where id=?",(m,)))
                need(model.get("historical_superseded_model")==old and not model.get("unassigned_intake_competitors"),"child model metadata drift")
                own={s for s,v in route.items() if v==m}; ownlex={identities[s][0] for s in own}
                need({s for s, in query(c,"select membership_id from binding where model_id=?",(m,))}==own,"child exact bindings mismatch")
                rr=one(c,f"select payload from {rt} where model=?",(m,))
                pp=one(c,f"select payload from {POOL} where rank_table=? and model=?",(rt,m))
                r,p=json.loads(rr),json.loads(pp)
                need(r[FLAG] and r[STRICT] is None and not r["open_prior_competitors"] and not r["open_internal_competitors"]
                     and not r["open_external_competitors"] and p["strict_recorded_representative"] is None and
                     not p["recorded_competitors"] and not p["unbounded_or_overlapping_recorded_competitors"] and not r["global_certified"] and
                     not p["global_certified"] and not r["coverage_complete"] and not p["coverage_complete"],"child pool needs independent review")
                cand={z["lexeme"]:z["F"] for z in r["documented_candidates"]}
                need(set(cand)==ownlex and len(cand)==len(r["documented_candidates"]) and all(
                    list(query(c,"select F_lower,F_upper from binding where membership_id=?",(s,))[0])==cand[identities[s][0]]
                    for s in own),"child documented roster mismatch")
                F=[max(z[ixx] for z in cand.values()) for ixx in (0,1)]
                top=max([z["maximum_F"] for z in caps]+[v[1] for i,v in cand.items() if i!=w])
                need(cand[w][0]==F[0] and top<F[0] and F==r["frequency_bounds"] and p["representative_F_lower"]==F[0]
                    and r["documented_representative"]==p["documented_representative"]==w
                    and r["possible_documented_representatives"]==p["possible_documented_representatives"]==[w],"not strictly dominant")
                out.append(dict(rank_table=rt,model=m,predecessor=old,winner=w,F=F,maximum_possible_F=top,
                    archive_all_caps=caps,archive_pins={t:pins[ix] for t,pins in zip(ARCHIVES,archive_cfg,strict=True)},
                    owner_event_pins={k:h(p) for k,p in events},exact_scopes={s:list(identities[s]) for s in sorted(own)},
                    routed_out_scopes={s:{"destination":v,"identity":identities[s],"comparison":False} for s,v in sorted(route.items()) if s not in own},
                    rank_payload_sha256=h(rr),current_recorded_pool_sha256=h(pp)))
    need(len(out)==8,"proof census")
    return {"models":out,"global_certified":False,"scope":"all pinned archived predecessor rivals plus exact current documented and recorded child; no assignment, transfer, or global inventory assertion"}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input",type=Path); parser.add_argument("output",type=Path,nargs="?")
    args=parser.parse_args()
    with sqlite3.connect(args.input.resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as db:
        db.execute("PRAGMA query_only=ON")
        value=compile_db(db)
    body=json.dumps(value,ensure_ascii=False,indent=2,sort_keys=True,allow_nan=False)+"\n"
    if args.output:
        with args.output.open("x",encoding="utf-8") as f: f.write(body)
    else: print(body,end="")
if __name__=="__main__": main()
