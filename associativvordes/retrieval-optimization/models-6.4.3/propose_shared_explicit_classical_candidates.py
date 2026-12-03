"""Screen exact native donor clauses against other already evidenced classical pivots."""
from argparse import ArgumentParser
from collections import Counter,defaultdict,deque
from hashlib import sha256
from pathlib import Path
import gzip,json
from inventory_model_frequency_scopes import dump
from reopen_classical_model_chains import latin,read_classical
from verify_english_gcide_first_models import load

PENDING={"et11:membership:"+x for x in ("4432","11876","664")}
ADMITTED={"exact_confirmed_archive_scope","owner_accepted","prior_owner_working_scope"}

def standard(l,pin,book,roles=None):
    """Native publisher payload remains attached to its source locator."""
    src="fr-tlfi-audited-exact-formation-cues.full" if l=="fr" else "it-treccani-current-pos-formation-cues"
    for x in load(pin,src,"output_sha256"):
        if l=="fr":
            eligible=x["scope_loci"]; source=x["exact_article"]; n=[]
            for a in x["reviewed_clues"]:
                if a["type"]=="historical_latin_clue" and not a["local_alternative_hypothesis"]:
                    if roles is not None:
                        role=roles.get((x["word"],latin(a["donor"])))
                        if role!={"literal_donor_eligible_for_exact_reading_review"}:continue
                    n.append((a["donor"],a["classical_source_locus"]))
        else:
            if x["explicitly_alternating_documentary_derivation"]:continue
            eligible=[k[:2] for k in x["current_archive_exact_PoS_scopes"]]; source=x["publisher_article"]
            n=[(z["literal"],x["original_etymology_sha256"]) for z in x["leads"] if z["kind"]=="named_Latin_antecedent"]
        if len(n)==1:
            donor,cite=n[0]; yield eligible,donor,source,cite
def graph(readings):
    g={}
    for k,rr in readings.items():
        if len(rr)!=1 or len(rr[0]["stated_parent_keys"])!=1:continue
        parent,=rr[0]["stated_parent_keys"]
        if parent!=k:g[k]=(parent,rr[0]["entry"],rr[0]["byte_sha256"])
    return g
def routes(w,lewis,filtered=False):
    scope=load(w,"integrated-model-scope-evidence","scope_sha256")
    idx={q["scope"]:q for q in scope}
    q=json.loads((w/"transitive-documented-model-neighbors-receipt.json").read_text())
    pivot=defaultdict(lambda:defaultdict(set));c=Counter(); anchors=[]
    roles=defaultdict(set) if filtered else None
    if filtered:
        notes=load(w,"tlfi-historical-source-role-audit","output_sha256")
        for e in notes:
            for v in e["nonredistributed_source_tokens"]:
                roles[e["word"],latin(v["literal_candidate"])].add(v["status"])

    for a in scope:
        if a["authority"] not in ADMITTED or not a["documented_model"] or ":latin-pivot:" not in a["documented_model"]:continue
        stem=a["documented_model"].split(":latin-pivot:")[1]
        if not stem.isalpha():continue
        family=a["family"]
        pivot[family][stem].add(("latin-pivot:"+stem,a["documented_first_component"]))
    for i,mid,stem,anchor,check in q["source_linked_historical_prefix_anchors"]:
        a=idx[i]; f=a["family"]
        if a["documented_model"]!=mid:raise ValueError("anchor no longer belongs to current model")
        base=mid.split(":",4)[-1]
        pivot[f][stem].add((base,a["documented_first_component"]))
    classical=read_classical(lewis); g=graph(classical)
    for l in ("fr","it","de"):
        if l=="de":
            src=load(w,"pfeifer-expanded-exact-editorial-paragraph-leads","output_sha256")
            items=[]
            for e in src:
                heads=[(q["spelling"],q["classical_prior_locus"]) for q in e["historical_cues"]
                       if q["kind"]=="latin_prior_lexical_term" and not (q["ambiguous_wording"] or q["comparative_only"]) and "classical_prior_locus" in q]
                if len(heads)==1:
                    s,ptr=heads[0];items.append((e["scope_ids"],s,e["url"],ptr))
        else:items=standard(l,w,classical,roles)
        for links,raw_head,publication,locator in items:
            head=latin(raw_head); seen=set(); search=[]; seq=[]; cur=head
            while cur not in seen:
                seen.add(cur);seq.append(cur)
                if cur not in g:break
                new,eid,dig=g[cur];search.append([cur,new,eid,dig]);cur=new
            for i,f in links:
                t=idx[i]
                if t["documented_model"] or i in PENDING or t["authority"] not in ADMITTED:continue
                if (t["family"],t["language"])!=(f,l):raise ValueError("literal witness refers to another immediate scope")
                options={q for stem in seq for q in pivot[f][stem]}
                if len(options)!=1:
                    c[l,"no_earlier_documented_classical_pivot" if not options else "several_competing_classical_pivots"]+=1;continue
                (model,component),=options;c[l,"candidate_shared_earliest_model_requires_native_reading_review"]+=1
                anchors.append(dict(archive_id=i,language=l,family=f,word=t["word"],lexeme=t["lexeme"],sense=t["sense"],
                    explicit_native_source=publication,immediate_named_Latin_source=raw_head,native_witness_locator=locator,
                    historical_preserved_strict_path=search,proposed_first_component=component,
                    proposed_model=f"stage643:model:{f.split(':')[-1]}:{l}:{model}",not_promoted_to_absolute_first_model=True,
                    competing_source_not_imputed=False,normative_membership_changed=False,model_pool_closed=False))
    output="documentary-shared-classical-roles-filtered-candidate-routes" if filtered else "documentary-shared-classical-candidate-routes"
    o=dict(available_proposed_reconciliation_routes=len(anchors),
           scope_census=[[l,r,n] for (l,r),n in sorted(c.items())],
           production_changed=False,output_sha256=dump(w/(output+".jsonl.gz"),anchors))
    (w/(output+"-receipt.json")).write_text(json.dumps(o,sort_keys=True,indent=2)+"\n")
    print(o,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for a in ("work","lewis"):p.add_argument("--"+a,type=Path,required=True)
    p.add_argument("--enforce-tlfi-role",action="store_true")
    k=p.parse_args();routes(k.work,k.lewis,k.enforce_tlfi_role)
