"""Reconcile two exactly scoped, historically pruned competitors, without altering any hold."""
import json
from pathlib import Path
import sqlite3
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"d176-audited-rosters"))
from apply_audited import one, need, asmultiset, get, documented, RANKS

M="stage643:model:"
QUIS=M+"quis:en:prefix:back:re"
FIN=M+"fin:de:prefix:limit:de"
CHILD=M+"quis:en:latin-pivot:quaestio"
Q23="stage643_v23_exact_protected_rank_scope_pruning"
F10="stage643_v10_exact_scope_rank_pruning"
HISTORY="stage643_owner_postroot_batch_model_split_history"
AR="stage643_original_cap_model_disposition"
POOL="stage643_current_recorded_pool"
PIN={
 QUIS: (("3d9e58fe1a999cb605e88efc07238c9052cf557ad7c3ec103a659f9c4a964dc6","0d4d1ce642d281bb4d8cb0c69428e13bbba0fe7a7d9027c3d584131a37560877"),
 ("2b32ae7c48b2afd0fb4b273d6ef4cc6c6fb3ef7a221ae11b3423d5e783108cb1","f0e24a9a67d498136038ff30179178f45527f0d16978d143088a5476439b292f"),
 {126:"1edfb768827953cadc958bdc67556df5e9d3f024036bc91fa68440bec8ea6316",153:"3cf0fbf3020092780437fa0d3a12a789ea0c4d972435664752be21c39281bfea"}, "9705"),
 FIN: (("75ab5e76c7dc39cb7a7d4b3fe40b2fc7c414af95aaaa2cc76820d7ec8a2fe17c","1017cba2b33467df3a06312d15eb9667b9ce453f46c155524d2ac034d41b7f62"),
 ("1c1217bd74d833111a2eabb8a14863e9c67c8cb48519a59326a161448effa14a",)*2,
 {126:"01047da43476ae86a90624aac175097a31c5b12fe0ef4dbcb79342192e03f36c"}, "4223")}
LOCK="et11:membership:4225"

def pool(c,t,m):
    return get(c,f"SELECT payload FROM {POOL} WHERE rank_table=? AND model=?",(t,m))

def evaluate(c):
    output=[]
    for m,(archives,prunes,history,suffix) in PIN.items():
        w="et11:lexeme:"+suffix
        member="et11:membership:"+suffix
        need(dict(c.execute(f"SELECT revision,payload FROM {HISTORY} WHERE legacy_model=?",(m,))).keys()==history.keys(),"unexpected history set")
        live={}
        for rev,pin in history.items():
            h=get(c,f"SELECT payload FROM {HISTORY} WHERE legacy_model=? AND revision=?",(m,rev),pin)
            r=h["exact_scope_routing"]
            need(h["authority"]=="user_direct_correction" and h["legacy_model_survives"] and
                 r.keys()==h["original_admitted_binding_locks"].keys() and
                 (not live or set(r)=={x for x,y in live.items() if y==m}),"incomplete owner routing")
            live.update(r)
        need({x for x,y in live.items() if y==m}=={member},"unexpected retained admitted scopes")
        need(c.execute("SELECT membership_id FROM binding WHERE model_id=?",(m,)).fetchall()==[(member,)],"uncovered admitted scope")
        for a,b in live.items():
            need(one(c,"SELECT model_id FROM binding WHERE membership_id=?",(a,))==(b,),"binding routing drift")
        for t,ap,pp in zip(RANKS,archives,prunes,strict=True):
            rank=get(c,f"SELECT payload FROM {t} WHERE model=?",(m,))
            roster=pool(c,t,m)
            archive=get(c,f"SELECT payload FROM {AR} WHERE model=? AND rank_table=?",(m,t),ap)
            current=roster["recorded_competitors"]
            bounded=[]
            if m==QUIS:
                p=get(c,f"SELECT payload FROM {Q23} WHERE model=? AND rank_table=?",(m,t),pp)
                removed=p["exact_removed_edges"]
                need(p["original_hold_and_correct_model_untouched"] and p["new_strict_recorded_representative"]==w
                     and len(removed)==len(p["proof"])==3 and {x[1] for x in removed}=={x["scope"] for x in p["proof"]},"incomplete historical prune")
                cp=pool(c,t,CHILD)["recorded_competitors"]
                for proof in p["proof"]:
                    a=proof["scope"]
                    d=get(c,"SELECT payload FROM direct_model_review WHERE scope=?",(a,),proof["protected_decision_sha256"])
                    b=get(c,"SELECT payload FROM membership WHERE id=?",(proof["base"],),proof["base_sha256"])
                    i=get(c,"SELECT payload FROM intake_identity WHERE id=?",(a,))
                    le,=one(c,"SELECT DISTINCT lexeme_id FROM ipm_scope WHERE id=?",(a,))
                    need(proof["correct_historical_model"]==CHILD and d["protected"] and d["membership_unchanged"]
                         and d["preferred_model"]==CHILD and d["model_choices"]==[CHILD]
                         and d["lexeme"]==le and i["sense_id"]==proof["sense"] and b["documented_model"]==CHILD
                         and one(c,"SELECT protected FROM residual WHERE id=?",(a,))==(1,)
                         and c.execute("SELECT model_id FROM binding WHERE membership_id=?",(a,)).fetchone() is None,
                         "protected scope or typed formation drift")
                    edges=[x for x in cp if x[0]=="internal" and x[1]==a]
                    need(len(edges)==1,"protected candidate lost in child")
                    bounded.append(dict(scope=a,child=CHILD,child_recorded_edge=edges[0]))
            else:
                p=get(c,f"SELECT payload FROM {F10} WHERE model=? AND rank_table=? AND scope=?",(m,t,LOCK),pp)
                removed=[p["previous_exact_edge"]]
                d=get(c,"SELECT payload FROM direct_model_review WHERE scope=?",(LOCK,),
                      "90d5e4a1bba5915fca1eab180e22bd4323f8232eba36b09025d4890c22917a5c")
                r=get(c,"SELECT payload FROM residual WHERE id=?",(LOCK,),
                      "cdec97bf6e47025932142196bd6bb6845e27718fb17c7be9461a5793b898f970")
                le,lo,hi=one(c,"SELECT DISTINCT s.lexeme_id,l.F_lower,l.F_upper FROM ipm_scope s JOIN ipm_lexeme l ON l.id=s.lexeme_id WHERE s.id=?",(LOCK,))
                need(removed==[["internal",LOCK,100,100]] and d["protected"] and d["membership_unchanged"]
                     and d["lexeme"]==le and d["preferred_model"]==M+"fin:de:prefix:direction:ad"
                     and d["retained_model_choices"]==[M+"fin:de:prefix:direction:ad",M+"fin:de:latin-pivot:finio","counterfactual:de:fin:conversion:fin-adjective"]
                     and r["disposition"]=="conditional_historical_alternatives"
                     and c.execute("SELECT 1 FROM binding WHERE membership_id=?",(LOCK,)).fetchone() is None,
                     "conditional historical scope drift")
                observations=c.execute("""SELECT f.source_id,f.ipm_lower,f.ipm_upper,f.lexical_point_ipm,s.category
                    FROM ipm_lexeme_source f JOIN ipm_source s ON s.id=f.source_id
                    WHERE f.lexeme_id=? AND s.language='de' AND s.available=1 ORDER BY f.source_id""",(le,)).fetchall()
                need(len(observations)==4 and all(q[1]==0 and q[2]>0 and q[3] is None for q in observations),
                     "FIN bound lacks exact four-source interval coverage")
                bounded.append(dict(scope=LOCK,retained_models=d["retained_model_choices"],current_F=[lo,hi],
                                    recorded_IPM_observations=[list(q) for q in observations]))
            need(asmultiset(current+removed)==asmultiset(archive["recorded_competitors"]),"archived edge not accounted for")
            need(all(v[0]=="external" for v in current) and len({v[1] for v in current})==len(current),"unexpected competitor shape")
            need(not rank["open_internal_competitors"] and not rank["open_prior_competitors"]
                 and sorted((v[1],v[2]) for v in current)==sorted(map(tuple,rank["open_external_competitors"])),
                 "unexpected open scope")
            docs=rank["documented_candidates"]
            need(len(docs)==1 and docs[0]["lexeme"]==w,"undocumented current candidate")
            interval,poss,win=documented({p["lexeme"]:p["F"] for p in docs})
            lows=(rank["frequency_bounds"]==interval and roster["representative_F_lower"]==interval[0]
                 and roster["possible_documented_representatives"]==poss)
            upper=[v[-1] for v in current]+([bounded[0]["current_F"][1]] if m==FIN else [])
            need(win==w==rank["documented_representative"]==roster["documented_representative"]
                 and lows and all(u is not None and u<interval[0] for u in upper),"strict dominance not established")
            output.append(dict(rank_table=t,model=m,winner=w,F=interval,maximum_competing_upper=max(upper,default=None),
                 archived_payload_sha256=ap,prune_payload_sha256=pp,owner_events={str(k):v for k,v in history.items()},archived_pruned=removed,
                 current_competitors=current,protected=bounded,global_certified=False,coverage_complete=False))
    return output

if __name__=="__main__":
    with sqlite3.connect(Path(sys.argv[1]).resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as db:
        proof=evaluate(db)
    Path(sys.argv[2]).write_text(json.dumps(proof,ensure_ascii=False,indent=2,sort_keys=True)+"\n")
