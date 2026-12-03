"""Search pinned French etymology sections for exact but previously uncaptured donor formulations."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import json,re
from lxml import html
from inventory_model_frequency_scopes import dump
from audit_tlfi_direct_versus_comparative_routes import role
from propose_shared_explicit_classical_candidates import graph
from reopen_classical_model_chains import latin,read_classical
from verify_english_gcide_first_models import load

DONOR=re.compile(r"(?:(?:\bEmpr[.]|\bEmprunté[es]*|\bIssu[es]*)\s+(?:au|du|à la)\s+|(?<=\.\s)Du\s+|\ADu\s+)"
                 r"(?:b[.]\s+|bas\s+|latin\s+)?lat(?:in)?[.]?\s+(?:class[.]?\s+|pop[.]?\s+|imp[.]?\s+|médiév[.]?\s+|"
                 r"chrét[.]?\s+|tardif\s+|eccl[.]?\s+|de basse époque\s+|de l'époque impériale\s+)?"
                 r"([*]?[a-zāăēĕīĭōŏūŭà-ÿ-]{3,})(?=\b|\s|[,:;])")
HOLD={"et11:membership:4432","et11:membership:11876"}
def main(w,cache,lewis):
    v=load(w,"integrated-model-scope-evidence","scope_sha256")
    ss={a["scope"]:a for a in v}; pp=defaultdict(lambda:defaultdict(set))
    for a in v:
        m=a["documented_model"]
        if m and ":latin-pivot:" in m and a["authority"]=="exact_confirmed_archive_scope":
            k=m.split(":latin-pivot:")[-1]
            if k.isalpha():pp[a["family"]][latin(k)].add((m.split(":",4)[-1],a["documented_first_component"]))
    r=json.loads((w/"transitive-documented-model-neighbors-receipt.json").read_text())
    for i,m,k,*_ in r["source_linked_historical_prefix_anchors"]:
        a=ss[i]
        if a["documented_model"]!=m:raise ValueError("historical documented anchor detached")
        pp[a["family"]][k].add((m.split(":",4)[-1],a["documented_first_component"]))
    graph_a=graph(read_classical(lewis));stats=Counter();out=[]
    for a in load(w,"fr-tlfi-priority-documentary-routes.full","output_sha256"):
        if a["status"]!="exact_head_and_POS_one_history":continue
        raw=(cache/(sha256(a["url"].encode()).hexdigest()+".html")).read_bytes()
        if sha256(raw).hexdigest()!=a["article_sha256"]:raise ValueError("exact source changed")
        tree=html.fromstring(raw)
        h,=[" ".join(q.text_content().split()) for q in tree.xpath('//*[contains(concat(" ",normalize-space(@class)," ")," s-etymology ")]')
            if q.text_content().strip()]
        hd=sha256(h.encode()).hexdigest()
        if hd!=a["history_observation_slots"][0]["text_sha256"]:raise ValueError("history boundary changed")
        e={x[1] for x in DONOR.finditer(h) if role(h,x)=="literal_donor_eligible_for_exact_reading_review"}
        for i,f in a["exact_archive_scopes"]:
            s=ss[i]
            if s["documented_model"] or i in HOLD or s["authority"]!="exact_confirmed_archive_scope":continue
            if not e:stats["no_unqualified_primary_donor_wording"]+=1;continue
            hits=defaultdict(list)
            for p in sorted(e):
                if p.startswith("*"):stats["reconstructed_form_requires_independent_semantic_confirmation"]+=1;continue
                x=latin(p);path=[];seen=set()
                while x not in seen:
                    seen.add(x)
                    for eKey in pp[f][x]:hits[eKey].append([p,x,list(path)])
                    if x not in graph_a:break
                    a1,u,b=graph_a[x];path.append([x,a1,u,b]);x=a1
            if len(hits)!=1:
                stats["no_known_verified_first_model_anchor" if not hits else "competing_earlier_first_formations"]+=1;continue
            (m,c),=hits
            out.append(dict(archive_id=i,family=f,word=s["word"],lexeme=s["lexeme"],sense=s["sense"],language="fr",
                target_first_component=c,working_first_model="stage643:model:"+f.split(":")[-1]+":fr:"+m,
                observed_source=[a["canonical"],hd],documentary_path_loci=hits[m,c],primarily_borrowed_donors_as_printed=sorted(e),
                scope_remains_candidate_without_manual_validation=True,exact_native_POS=a["requested_pos"],production_changed=False))
            stats["one_exact_known_model_match_to_review"]+=1
    q=dict(candidate_round=len(out),counts=dict(stats),no_model_or_membership_granted=True,production_changed=False,
           output_sha256=dump(w/"french-extended-literal-latin-bridge-review.jsonl.gz",out))
    (w/"french-extended-literal-latin-bridge-review-receipt.json").write_text(json.dumps(q,sort_keys=True,indent=2)+"\n")
    print(q,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","cache","lewis"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args();main(a.work,a.cache,a.lewis)
