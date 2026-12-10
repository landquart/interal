"""Reconcile the SEQU prosecutor roster without merging any archived literal."""
import collections,hashlib,json,sys
from pathlib import Path
import sqlite3

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from apply_bounds import RANKS,documented,need,J,sha

EVENT="stage643_owner_postroot_batch_model_split_history"
ARCH="stage643_original_cap_model_disposition"
POOL="stage643_current_recorded_pool"
FLAG="new_or_changed_model_competitor_coverage_requires_recheck"
STRICT="strict_representative_within_documented_and_recorded_residual_pool"
GOOD="unique_in_documented_and_current_recorded_pool"
OLD="stage643:model:sequ:en:prefix:forward:pro"
TARGET="stage643:model:sequ:en:latin-pivot:prosecutor"
EXCLUDED="stage643_v117_sequ_prior_exact_literal_rank_guard"
ARCH_PINS=["6b1d90eea9010c32b7dc3df7bace9b5262c23f2561b2835f90caf468fa2fa648",
           "dfad0f00363555d4b879fc1abc8b05a9c4b9fce0187562af433401d5be68182b"]
EX_PINS=["9952c2b157da22e84366825ab6d7612e435810f26eca92f7dd0ada531f932756",
         "f373d9c366c33bb810a1e7be35b56774c0f6aed11a4649dfc7ea45d73bdb31dc"]
EVENT_PINS={126:"986779c37e2c667035f2cadf670ebc1a4ad0003b15a57187834bb931964f3a5d",
            141:"b13406e3112fb8436c7a0151bb18f232616457de443ed0a9372ade71e818279c"}
EDITION="4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99"
RAW_PINS={
 "overprosecute":(1038684,"0094daed9a1244e4142188defed2b73e9d5623e62ab32db5d11d18a5162256dc","verb","en-overprosecute-en-verb-Lbk32wYU","From over- + prosecute."),
 "reprosecution":(787607,"67e2b0e474779b49dfe49c4b7311597064b474570edc2a0d15a0844f4d13270a","noun","en-reprosecution-en-noun-WQyqutq3","From reprosecute + -ion or re- + prosecution.")
}
DOC={
 "prosecutable\tadj":("648eb8037165d3a839c047dca8347eb5d133aef6aac67dcbefd87b8653ee4ebb","a1be3557ba3ac210164f4afe11de64bfc56315c93d60647a1e85bb866ae1c5de",OLD),
 "nonprosecution\tadj":("e028775646e8de70a9473bbeed51a548db4dbce09d727f20e53221dfbf6e7ac2","9b3ba39880e542957e26337f97677c4cc28c6348d6d9c4e4408ebe3c633b7430",OLD),
 "nonprosecution\tnoun":("fa846871e7cd60c2b35f8bfd20f2d970d8e31db9e887d63c7d8e6d03624fb9c3","e727b7d8a81aadbb0b91a9ac55dee187f50c2a46a9ce4b2acb0e090a507a0050",OLD),
 "overprosecute\tverb":("30998e35cc11fdc7dc5ee215444a74a1af02a96df81a8545b7fdbb281a4e06b1","b79e3e11613edb0c2444795ca97751807d9a9b0261be61c42de1c43900c51bb0",OLD),
 "reprosecution\tnoun":("fac7e55cd5ac8bd3d1fb8f2e4d75113719d55264a2407adf76b2b1c0b32e0341","3a70d2f843e7a3db106b2eb6d9b9ff2a41131e7cfb0da04005c65ad0f82df21c",OLD),
 "prosecutorial\tadj":("1bb397c5b9e4349392dee4bc8497abc7fed09eeeaee4b2c62684e70f9d022216","5f5959bf00924f730f586ceef2d5c3771989df7109b6ac11301b0af529547aea",TARGET)
}

def ro(p):return sqlite3.connect(p.resolve().as_uri()+"?mode=ro&immutable=1",uri=True)
def h(p):return hashlib.sha256(p.encode()).hexdigest()
def get(c,q,a,pin=None):
    rows=c.execute(q,a).fetchall()
    need(len(rows)==1,"not an exact archived row")
    s=rows[0][0];need(pin is None or h(s)==pin,"source row changed");return json.loads(s)

def compile(c,source):
    need(sha(source)=="ce440d0cadce7b66800baa7b33c187c7e7a6fb4561e505c2b901c3bc21629194",
         "exact dictionary fragment bytes")
    raw={}
    for b in source.read_bytes().splitlines():
        p=json.loads(b);n=p["word"]
        index,digest,pos,se,etym=RAW_PINS[n]
        need(hashlib.sha256(b).hexdigest()==digest and p["lang_code"]=="en" and p["pos"]==pos and
             p["etymology_text"]==etym and len(p["senses"])==1 and p["senses"][0]["id"]==se and
             not p["senses"][0].get("form_of") and not p["senses"][0].get("alt_of"),"bare literal not tied to exact head witness")
        need(n not in raw,"duplicate bare head")
        raw[n]=[EDITION,index,0,digest,se]
        need(not c.execute("SELECT 1 FROM lexical_identity WHERE language='en' AND lower(word)=?",(n,)).fetchone(),
             "new lexical membership could change roster")
    need(set(raw)==set(RAW_PINS),"raw head census")
    keys={}
    for ref,(i,pin,m) in DOC.items():
        d=get(c,"SELECT payload FROM stage643_v181_reconciled_census WHERE id=?",(i,),pin)
        need(d["reference"]==ref and (d.get("v181_whole_typed_model") or d.get("whole_typed_model"))==m
             and d["source_articles"]==1 and not d["supplementary_slots"] and len(d["slots"])==1,"typed role changed")
        v=d["slots"][0]
        need(v["status"]=="documented_formation_admission_separate" and v["model"]==m and not v["holds"]
             and not v["form_of"] and not v["alt_of"] and any(u["model"]==m for u in v["proofs"]),"unproved role")
        name=ref.split("\t")[0]
        if name in raw:need(v["source"]==raw[name],"typed evidence is not original literal head")
        keys[ref]=[i,pin,m]
    need([i for i, in c.execute("SELECT id FROM stage643_v181_reconciled_census WHERE instr(payload,?)>0",('"'+TARGET+'"',))]
         ==[DOC["prosecutorial\tadj"][0]],"untested explicit child scope")
    for t in ("direct_model_review","direct_preferred_model","residual"):
        need(not c.execute(f"SELECT 1 FROM {t} WHERE instr(payload,?)>0 LIMIT 1",('"'+TARGET+'"',)).fetchone(),
             "protected additional child scope")
    ev=c.execute(f"SELECT revision,payload FROM {EVENT} WHERE legacy_model=? ORDER BY revision",(OLD,)).fetchall()
    need({r:h(p) for r,p in ev}==EVENT_PINS,"owner event drift")
    route={};ident={}; prior=None
    for rev,p in ev:
        x=json.loads(p);a=x["original_admitted_binding_locks"];b=x["exact_scope_routing"]
        need(x["authority"]=="user_direct_correction" and x["legacy_model_survives"]
             and not x["archived_original_competitors_require_scope_routing"] and not x["comparator_arrays_copied_to_children"]
             and not x["suspended_scope_locks_kept_on_legacy"] and b.keys()==a.keys() and
             (prior is None or prior==set(a)),"owner identity unresolved")
        for sc,v in a.items():
            lock=(v['lexeme'],v['sense'],v['word'])
            need(v["scope"]==sc and (sc not in ident or ident[sc]==lock),"historical scope drift")
            ident[sc]=lock
        route.update(b);prior={sc for sc,n in b.items() if n==OLD}
    sql="""SELECT b.model_id,m.lexeme_id,m.sense_id,i.word FROM binding b JOIN membership m ON b.membership_id=m.id
           JOIN lexical_identity i ON i.id=m.lexeme_id WHERE m.id=?"""
    for sc,m in route.items():
        need(c.execute(sql,(sc,)).fetchall()==[(m,*ident[sc])],"retained current scope changed")
    exact={sc:list(ident[sc]) for sc,n in route.items() if n==TARGET}
    need(set(exact)=={"et11:membership:10540"} and set(exact)=={sc for sc, in c.execute("SELECT membership_id FROM binding WHERE model_id=?",(TARGET,))},
         "current child membership not fully accounted")
    result=[]
    for t,ap,ep in zip(RANKS,ARCH_PINS,EX_PINS,strict=True):
        a=get(c,f"SELECT payload FROM {ARCH} WHERE rank_table=? AND model=?",(t,OLD),ap)
        g=get(c,f"SELECT payload FROM {EXCLUDED} WHERE rank_table=? AND model=?",(t,OLD),ep)
        p0=get(c,f"SELECT payload FROM {POOL} WHERE rank_table=? AND model=?",(t,OLD))
        p1=get(c,f"SELECT payload FROM {POOL} WHERE rank_table=? AND model=?",(t,TARGET))
        excluded=g["exact_removed_legacy_comparison"]
        need(excluded[1]=="pursue" and g["form_only_exclusion_remains_archived"]=="et11:membership:10533"
             and g["canonical_membership_and_frequency_unchanged"] and g["no_lexical_identity_created"]
             and g["original_single_literal_source_head_scope"]["edition"]==EDITION
             and not c.execute("SELECT 1 FROM membership WHERE id=?",(g["form_only_exclusion_remains_archived"],)).fetchone(),
             "previous exact form-only exclusion does not carry")
        past=a["recorded_competitors"]
        def multi(xs):return collections.Counter(map(tuple,xs))
        need(multi(p0["recorded_competitors"]+p1["recorded_competitors"]+[excluded])==multi(past)
             and len(past)==9,"predecessor archive not fully accounted")
        for _,raw_event in ev:
            r,pp=map(json.loads,json.loads(raw_event)["original_rank"][t])
            need(multi(pp["recorded_competitors"]+[excluded])==multi(past) and
                 not r["open_internal_competitors"] and not r["open_prior_competitors"],"historical owner output mismatch")
        for z in p0["recorded_competitors"]+p1["recorded_competitors"]:
            ref=z[1]; role=(keys[ref][2] if ref in keys else None)
            if ref in raw:
                n=ref+"\t"+RAW_PINS[ref][2]
                need(any(v[1]==n and v[2:]==z[2:] for v in p0["recorded_competitors"]),"archived bare or typed compare lost")
                role=keys[n][2]
            need(role==(TARGET if z in p1["recorded_competitors"] else OLD),"competitor not retained in proved roster")
        rank=get(c,f"SELECT payload FROM {t} WHERE model=?",(TARGET,))
        ds={x["lexeme"]:x["F"] for x in rank["documented_candidates"]}
        need(set(ds)=={x[0] for x in exact.values()} and len(ds)==len(rank["documented_candidates"]),"child candidate mismatch")
        F,poss,w=documented(ds);live=p1["recorded_competitors"]
        need(rank[FLAG] and rank[STRICT] is None and not rank["open_internal_competitors"] and not rank["open_prior_competitors"]
             and sorted(map(tuple,rank["open_external_competitors"]))==sorted((x[1],x[2]) for x in live)
             and p1["strict_recorded_representative"] is None and poss==p1["possible_documented_representatives"]
             and w=="et11:lexeme:10540"==rank["documented_representative"]==p1["documented_representative"]
             and F==rank["frequency_bounds"] and p1["representative_F_lower"]==F[0] and all(x[-1]<F[0] for x in live),
             "child exact strict choice not verified")
        result.append(dict(rank_table=t,model=TARGET,winner=w,F=F,current_retained=live,parent_retained=p0["recorded_competitors"],
                           prior_archived_exclusion=excluded,old_archive_sha256=ap,dated_scope_guard_sha256=ep,exact_scopes=exact))
    return dict(models=result,typed_census=keys,bare_literal_exact=raw,full_edition_sha256=EDITION,
           source_scan_count=1499161,archive_artifact=16067239172,
           authority_events={str(k):v for k,v in EVENT_PINS.items()},global_certified=False)

if __name__=="__main__":
    with ro(Path(sys.argv[1])) as db:y=compile(db,Path(sys.argv[2]))
    Path(sys.argv[3]).write_text(json.dumps(y,ensure_ascii=False,indent=2,sort_keys=True)+"\n")
    print(J([dict(t=z["rank_table"],F=z["F"],winner=z["winner"]) for z in y["models"]]))
