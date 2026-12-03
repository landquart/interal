"""Find English source-labelled Latin ancestry sharing a verified earliest formative."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from pathlib import Path
import json
from inventory_model_frequency_scopes import dump,sql,MEMBER_LOCK,digest
from propose_shared_explicit_classical_candidates import graph
from reopen_classical_model_chains import read_classical,latin
from verify_english_gcide_first_models import load
from audit_english_gcide_historical_cues import URL

POS={"noun":{"n."},"verb":{"v.","v. t.","v. i."},"adj":{"a."},"adv":{"adv."}}
def run(w,member,lewis):
    if digest(member)!=MEMBER_LOCK:raise ValueError("current exact model authority changed")
    scope=load(w,"integrated-model-scope-evidence","scope_sha256")
    ss={a["scope"]:a for a in scope}
    mentions=load(w,"english-gcide-donor-role-audit","output_sha256")
    docs=load(w,"english-gcide-exact-historical-cues","output_sha256")
    roles=defaultdict(list)
    for m in mentions:
        roles[m["word"],m["article_POS"]].append(m)
    pivot=defaultdict(lambda:defaultdict(set))
    for a in scope:
        m=a["documented_model"]
        if m and ":latin-pivot:" in m and a["authority"]=="exact_confirmed_archive_scope":
            k=m.split(":latin-pivot:")[-1]
            if k.isalpha():pivot[a["family"]][latin(k)].add((m.split(":",4)[-1],a["documented_first_component"]))
    r=json.loads((w/"transitive-documented-model-neighbors-receipt.json").read_text())
    for i,m,k,*_ in r["source_linked_historical_prefix_anchors"]:
        a=ss[i]
        if a["documented_model"]!=m:raise ValueError("historical source anchor detached")
        pivot[a["family"]][k].add((m.split(":",4)[-1],a["documented_first_component"]))
    gr=graph(read_classical(lewis));out=[];dis=Counter()
    with sql(member) as d:
      pos={"et11:membership:"+i:p for i,p in d.execute("SELECT id,pos FROM archive_evidence WHERE archive_status='confirmed'")}
      for a in docs:
        g=a["word"]
        for i,f in a["exact_archive_scopes"]:
            s=ss[i]
            if s["documented_model"] or i=="et11:membership:664" or s["authority"]!="exact_confirmed_archive_scope":continue
            bind=[d for p in POS.get(pos.get(i),()) for d in roles.get((g,p),())]
            if len(bind)!=1:dis["no_independent_unique_archive_POS_donor_record"]+=1;continue
            q,=bind;hits=defaultdict(list);direct=0
            for t,state,_ in q["label_role_terms"]:
                if state!="explicit_Latin_source_for_exact_reading":continue
                x=latin(t);seq=[];visited=set()
                while x not in visited:
                    visited.add(x)
                    for model in pivot[f][x]:
                        hits[model].append(dict(printed_source=t,physical_ancient_locus=x,strict_classical_edges=list(seq)))
                    if x not in gr:break
                    h,e,l=gr[x];seq.append([x,h,e,l]);x=h
            if len(hits)!=1:
                dis["no_exact_common_first_formative_anchor" if not hits else "several_distinct_prior_models_could_explain_current_article"]+=1;continue
            (model,component),=hits
            out.append(dict(scope=i,family=f,word=s["word"],archival_POS=pos[i],lexeme=s["lexeme"],sense=s["sense"],
                exact_GCIDE_source=URL,source_record=q["entry"],new_model_candidate="stage643:model:"+f.split(":")[-1]+":en:"+model,
                candidate_first_component=component,raw_evidence_paths=hits[model,component],no_automatic_scope_or_model_assignment=True))
            dis["single_matching_documented_earliest_family_route_pending_checked_text"]+=1
    s=dict(english_exact_historical_routes_for_review=len(out),no_frozen_labels_or_production_changed=True,
           review_states=dict(dis),output_sha256=dump(w/"english-shared-latin-candidate-bridge-review.jsonl.gz",out))
    (w/"english-shared-latin-candidate-bridge-review-receipt.json").write_text(json.dumps(s,sort_keys=True,indent=2)+"\n")
    print(s,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for a in ("work","member","lewis"):p.add_argument("--"+a,type=Path,required=True)
    a=p.parse_args();run(a.work,a.member,a.lewis)
