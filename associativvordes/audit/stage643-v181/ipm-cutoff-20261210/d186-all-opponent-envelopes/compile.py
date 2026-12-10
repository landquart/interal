"""Recompute all archived opponent caps under worst-case eligibility.
No opponent is dropped from the proof because its morphological route is open.
"""
import collections,gzip,hashlib,json,math,sys,unicodedata
from pathlib import Path
import sqlite3

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from apply_bounds import RANKS,documented,need,recalc,sha,J

EVENT="stage643_owner_postroot_batch_model_split_history"
ARCH="stage643_original_cap_model_disposition"
POOL="stage643_current_recorded_pool"
FLAG="new_or_changed_model_competitor_coverage_requires_recheck"
STRICT="strict_representative_within_documented_and_recorded_residual_pool"
GOOD="unique_in_documented_and_current_recorded_pool"
VIEWS=("stage643_archive_head_disposition","stage643_archive_POS_disposition")
EXT_SHA="21620a9c20b389422f940f77cd0feffaf11dc045306d42fcbfcbe33f93adfb79"
EXT_POSITIVE_SHA="ad3c4e40bdc37978ea309bb79b321e05fd25ea56b3515fce1f4f107249e0d92e"
EXT_LIMITED_SHA="67c574465cfbb475d252345cae31d5a23f74eea5b3497df57447fae186a3f0af"
SPECS=[
 ("reg:en:prefix:di",
  ["reg:en:latin-pivot:directio","reg:en:latin-pivot:director"],
  {126:"c7aa19145dc47cfdbb6e0f51fc592e7500754dcb77ec225a3c018352c61c0e69",
   141:"89b851b77d84db233f66103d6d46f030f34def2157c43a37d04fe22b7698b9e8",
   164:"4e6eff80e518d010038223ae93ae67843db702b21ad9c5253a15076f78738926"},
  ["96f553daf6da6d8e5782242b2cd41925f4b6749fbb0da6e7305e5503819f5b9d",
   "d5120ee855956a9940672220c34fe4319d58a6748db06d38b15ec8f822065631"]),
 ("struct:en:prefix:direction:in",
  ["struct:en:latin-pivot:instructio"],
  {129:"e7b45469804b297d492c1869b4ef5964b4b4dba6b5f55d0add42b2781b942fc6"},
  ["00a9fcd282b63d0e912a13af02cbe1e273fd6a6c614f3d2923244201c9458c9f",
   "3ba21cba27177e2387182d48b551d490423d72fe44f337b777e682de0ecc4ecd"]),
 ("volu:de:prefix:back:re",
  ["volu:de:latin-pivot:revolutio"],
  {128:"c968713b37add0fd4b192ef883e845d15f730165ebbfe1acc64869a05e7a7537",
   139:"fe17e2efadf5150615a09ab872707c860fb36419ef055af6616dd6944be6e2f0"},
  ["ded688c4f2c8d9ee5fb04d7fcd54202ce11ad639b3d2ededd783f5097cdd01e6",
   "8692b21b11fa860495390b4fa6195c8a3634b374082c061e6a86da88fab210ee"])
]
PREFIX="stage643:model:"

def ro(p):return sqlite3.connect(p.resolve().as_uri()+"?mode=ro&immutable=1",uri=True)
def h(p):return hashlib.sha256(p.encode()).hexdigest()
def one(c,q,a):
    r=c.execute(q,a).fetchall()
    need(len(r)==1,f"not one source row {a}")
    return r[0][0]

def key(w):return "".join(ch for ch in unicodedata.normalize("NFKC",w.casefold()) if ch.isalpha())

def read_full(path):
    need(sha(path)==EXT_SHA,"historical external ledger checksum")
    with gzip.open(path,"rt",encoding="utf-8") as f:
        rows=[json.loads(line) for line in f]
    d={(z["language"],z["word"]):z for z in rows}
    need(len(d)==len(rows)==5897,"historical external ledger census")
    return d

def bounded(row, cfg):
    l=row["language"]
    need(set(cfg)==set(row["IPM"])==set(row["observations"]), "source intervals incomplete")
    evid={z["source"]:z for z in row.get("original_caps",[])}
    need(len(evid)==len(row.get("original_caps",[])),"duplicate original source evidence")
    for s,ipm in row["IPM"].items():
        z=row["observations"][s]
        need(z["source_sha256"]==cfg[s]["sha256"],"source adaptation checksum")
        change=evid.get(s)
        if change:
            need(change["IPM"]==ipm and ipm[0]==change["prior_IPM"][0] and
                 (change["prior_IPM"][1] is None or ipm[1]<=change["prior_IPM"][1]),"bad historical cap interval")
        if ipm[1]==0:
            pin={"en/hermit_2016_en_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json":EXT_POSITIVE_SHA,
                 "en/hermit_2018_en_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json":EXT_LIMITED_SHA}
            need(change and s in pin and change["source_proof_sha256"]==pin[s],
                 "zero must have full original normalization preimage proof")
        if ipm!=z["IPM"] and not change:
            matches=[t for t in z["variant_rows"] if key(t[1])==key(row["word"])]
            need(l=="de" and matches and z["state"]=="normalization_or_alias_not_closed"
                 and len(matches)==len(z["variant_rows"]) and ipm==[0,sum(t[2] for t in matches)] and ipm[1]>0,
                 "unfounded spelling envelope")
    F,_=recalc(cfg,row["IPM"])
    need(abs(F[1]-row["F_upper"])<1e-10,"historic F cap not reproduced")
    return F[1]

def compile(c,source):
    cfg=collections.defaultdict(dict)
    for s,l,cat,digest in c.execute("SELECT id,language,category,sha256 FROM ipm_source WHERE available=1"):
        cfg[l][s]={"category":cat,"sha256":digest}
    proofs=[]; evidence={}
    for tail,children,event_pins,archive_pins in SPECS:
        old=PREFIX+tail
        lang=tail.split(":")[1]
        history=c.execute(f"SELECT revision,payload FROM {EVENT} WHERE legacy_model=? ORDER BY revision",(old,)).fetchall()
        need({r:h(p) for r,p in history}==event_pins,"history drift")
        archived={}
        for t,pin in zip(RANKS,archive_pins,strict=True):
            raw=one(c,f"SELECT payload FROM {ARCH} WHERE rank_table=? AND model=?",(t,old))
            need(h(raw)==pin,"archive proof drift")
            d=json.loads(raw);edges=d["recorded_competitors"]
            need(bool(edges) and all(e[0]=="external" for e in edges) and len({e[1] for e in edges})==len(edges),
                 "unbounded archive opponent type")
            vs={}
            caps=[]
            for e in edges:
                k=lang,e[1].split("\t",1)[0]
                z=source[k]
                evidence[k]=z
                cap=bounded(z,cfg[lang])
                need(abs(cap-e[-1])<1e-10,"exact archived spelling cap not reproduced")
                caps.append(dict(edge=e,evidence=list(k),maximum_F=cap))
            for tab in VIEWS:
                r=one(c,f"SELECT payload FROM {tab} WHERE rank_table=? AND model=?",(t,old))
                need(json.loads(r)["recorded_competitors"]==edges,"earlier archived roster mismatch")
                vs[tab]=h(r)
            archived[t]=dict(archive=pin,secondary=vs,edges=edges,documented={e['lexeme'] for e in d['documented_candidates']},caps=caps)
        route={};ident={}; prior=None
        for rev,p in history:
            d=json.loads(p); src=d["original_admitted_binding_locks"]; x=d["exact_scope_routing"];surv=old in x.values()
            need(d["authority"]=="user_direct_correction" and d["legacy_model_survives"]==surv
                 and d["archived_original_competitors_require_scope_routing"]==(not surv)
                 and (surv or rev==history[-1][0]) and not d["comparator_arrays_copied_to_children"]
                 and not d["suspended_scope_locks_kept_on_legacy"] and d["no_historical_membership_or_frequency_mutation"]
                 and src.keys()==x.keys() and (prior is None or prior==set(src)),"owner exact scope partition")
            historical={v["lexeme"] for v in src.values()}
            for t in RANKS:
                rr,pl=map(json.loads,d["original_rank"][t])
                need(pl["recorded_competitors"]==archived[t]["edges"] and
                     {v["lexeme"] for v in rr["documented_candidates"]}==historical and
                     not rr["open_internal_competitors"] and not rr["open_prior_competitors"] and
                     sorted(map(tuple,rr["open_external_competitors"]))==sorted((e[1],e[2]) for e in archived[t]["edges"]) and
                     (prior is not None or historical==archived[t]["documented"]),"historical recorded rivals or identities changed")
            for sc,v in src.items():
                lock=(v['lexeme'],v['sense'],v['word'])
                need(v["scope"]==sc and (sc not in ident or ident[sc]==lock),"historical scope drift")
                ident[sc]=lock
            route.update(x)
            prior={sc for sc,m in x.items() if m==old}
        sql="""SELECT b.model_id,m.lexeme_id,m.sense_id,i.word FROM binding b JOIN membership m ON b.membership_id=m.id
               JOIN lexical_identity i ON i.id=m.lexeme_id WHERE m.id=?"""
        for sc,m in route.items():
            need(c.execute(sql,(sc,)).fetchall()==[(m,*ident[sc])],"current binding mismatch")
        if not prior:
            need(not c.execute("SELECT 1 FROM model WHERE id=?",(old,)).fetchone()
                 and not c.execute(f"SELECT 1 FROM {POOL} WHERE model=?",(old,)).fetchone(),"archived predecessor reappeared")
        for tail2 in children:
            m=PREFIX+tail2
            for tab in ("residual","direct_model_review","direct_preferred_model"):
                need(not c.execute(f"SELECT 1 FROM {tab} WHERE instr(payload,?)>0 LIMIT 1",('"'+m+'"',)).fetchone(),
                     "separate held scope requires disposition")
            refs={json.loads(p)["reference"] for p, in c.execute(
                 "SELECT payload FROM stage643_v181_reconciled_census WHERE instr(payload,?)>0",('"'+m+'"',))}
            md=json.loads(one(c,"SELECT payload FROM model WHERE id=?",(m,)))
            need(md.get("historical_superseded_model")==old and md.get("unassigned_intake_competitors") in ([],"[]"),
                 "additional model roster not reconciled")
            exact={sc:list(ident[sc]) for sc,n in route.items() if n==m}
            need(exact and set(exact)=={sc for sc, in c.execute("SELECT membership_id FROM binding WHERE model_id=?",(m,))},
                 "current child has an unaccounted scope")
            for t in RANKS:
                v=archived[t]
                byref={x["edge"][1]:x for x in v["caps"]}
                need(refs<=set(byref),"additional typed child reference outside archive envelope")
                rank=json.loads(one(c,f"SELECT payload FROM {t} WHERE model=?",(m,)))
                current=json.loads(one(c,f"SELECT payload FROM {POOL} WHERE rank_table=? AND model=?",(t,m)))
                live=current["recorded_competitors"]
                need(rank[FLAG] and rank[STRICT] is None and not rank["open_prior_competitors"] and not rank["open_internal_competitors"]
                     and current["strict_recorded_representative"] is None and
                     all(e[0]=="external" and e[1] in byref and tuple(e[:3])==tuple(byref[e[1]]["edge"][:3]) for e in live)
                     and sorted(map(tuple,rank["open_external_competitors"]))==sorted((e[1],e[2]) for e in live),
                     "untracked current competitor")
                candidates={z["lexeme"]:z["F"] for z in rank["documented_candidates"]}
                need(set(candidates)=={x[0] for x in exact.values()} and len(candidates)==len(rank["documented_candidates"]),
                     "candidate set mismatch")
                F,poss,w=documented(candidates)
                top=max([x["maximum_F"] for x in v["caps"]]+[e[-1] for e in live])
                need(w and w==rank["documented_representative"]==current["documented_representative"]
                     and current["possible_documented_representatives"]==poss and F==rank["frequency_bounds"]
                     and current["representative_F_lower"]==F[0] and top<F[0],
                     "not strictly dominant for archived rivals' worst assignment")
                proofs.append(dict(rank_table=t,model=m,predecessor=old,winner=w,F=F,archive_sha256=v["archive"],
                     older_views=v["secondary"],archive_all_caps=v["caps"],maximum_possible_F=top,current_retained=live,
                     exact_scopes=exact,history={str(k):v for k,v in event_pins.items()}))
    return dict(models=proofs,source_archive_sha256=EXT_SHA,source_excerpt_sha256=h(J([evidence[k] for k in sorted(evidence)])),
                source_profile_count=len(evidence),
                scope="all recorded predecessor spelling envelopes; neither admission nor role is required or altered",
                global_certified=False)

def load_excerpt(path):
    d=json.loads(path.read_text())
    need(d["original_gzip_sha256"]==EXT_SHA,"excerpt provenance")
    rows=d["rows"];p={(z["language"],z["word"]):z for z in rows}
    need(len(p)==len(rows),"duplicate historic source profile")
    return p

if __name__=="__main__":
    db,source,out=map(Path,sys.argv[1:4])
    is_full=source.suffix==".gz"
    data=read_full(source) if is_full else load_excerpt(source)
    with ro(db) as c:y=compile(c,data)
    out.write_text(json.dumps(y,ensure_ascii=False,indent=2,sort_keys=True)+"\n")
    if len(sys.argv)>4 and is_full:
        Path(sys.argv[4]).write_text(json.dumps(dict(original_gzip_sha256=EXT_SHA,rows=[data[k] for k in sorted({tuple(b["evidence"]) for z in y["models"] for b in z["archive_all_caps"]})]),
                                               ensure_ascii=False,indent=2,sort_keys=True)+"\n")
    print(J([dict(t=z["rank_table"],m=z["model"],winner=z["winner"],F=z["F"],max=z["maximum_possible_F"]) for z in y["models"]]))
