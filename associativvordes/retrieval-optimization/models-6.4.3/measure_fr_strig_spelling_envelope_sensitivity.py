"""Evaluate explicit French spelling scenarios; never certify a lexical bound."""
from argparse import ArgumentParser
from decimal import Decimal
import json
from pathlib import Path
from inventory_model_frequency_scopes import dump
from review_frequency_model_frontier import recalc
from verify_english_gcide_first_models import load
from recover_public_wac_unigrams import SOURCES, norm_ipm

WAC="fr/sorted.fr.lemma.unigrams.cleaned_recommended_min100_ipm6.json"
BOOK="fr/lexique383.livres.lemma.cleaned_ipm6.json"
WIKI="fr/lexik.wikipedia.lemma.cleaned_ipm6.json"

def projection(rows, field, absolute_unit):
    # Round each publisher-listed category up. Use the larger of head and surface
    # calculations rather than adding both views of overlapping token counts.
    if not rows: return None
    if field=="books":
        by_pos={}
        for _,lemma,form,p,_,l,f in rows:
            a=by_pos.setdefault((lemma,p),[Decimal(0),{}])
            a[0]=max(a[0],Decimal(l))
            a[1][form]=max(a[1].get(form,Decimal(0)),Decimal(f))
        return float(sum(max(a+absolute_unit,sum(b.values())+absolute_unit*len(b)) for a,b in by_pos.values()))
    return float(sum(Decimal(r[3])+absolute_unit for r in rows))

def run(w,repo):
    raw={x["head"]:x for x in load(w,"stage643-french-frwac-observed-competition-bucket-census","output_sha256")}
    pubs={x["word"]:x for x in load(w,"stage643-french-constringere-publisher-role-census","output_sha256")}
    need=load(w,"stage643-constringere-missing-bound-evidence-budget","output_sha256")
    cfg={x["id"]:x for x in json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"] if x["language"]=="fr"}
    den=SOURCES["fr"][3]
    out=[]
    for n in need:
        h=n["word"]; wac=raw[h]; pub=pubs[h]
        counts=sum(z[2] for forms in wac["original_case_preserved_row_locators"].values() for z in forms)
        lanes=dict(n["original_present_exact_literal_upper_scenario"])
        # Include every enumerated WaCky variant. Round upwards beyond output precision.
        lanes[WAC]=float(norm_ipm(counts,den)+Decimal("0.000001"))
        for src,f in [(BOOK,"books"),(WIKI,"wiki")]:
            loc=pub["book_publisher_enumerated_forms" if f=="books" else "wiki_literal_rows_not_assigned_to_a_sense"]
            v=projection(loc,f,Decimal("0.01") if f=="books" else Decimal("0.001"))
            if v is not None:
                lanes[src]=max(v,lanes.get(src,0))
        F,_=recalc([dict(source=s,ipm=[0,lanes.get(s)]) for s in cfg],cfg)
        out.append(dict(word=h,scenario_display_based_source_values=lanes,raw_wac_probed_variants_total_count=counts,
                        scenario_F_upper=F[1],incumbent_verified_F_lower=n["incumbent_verified_positive_floor"],
                        strictly_below_incumbent_only_in_spelling_scenario=F[1]<n["incumbent_verified_positive_floor"],
                        known_open_source_scopes=[s for s in cfg if s not in lanes],
                        not_lexical_source_caps=True,source_spelling_preimages_not_certified=True,
                        actual_exclusions_or_membership_changes=False,production_changed=False))
    name="stage643-fr-constringere-probed-spelling-scenario"
    k=dict(conditional_only=True,scenarios=len(out),conditional_numeric_noncompetitors=sum(x["strictly_below_incumbent_only_in_spelling_scenario"] for x in out),
           actually_closed_models=0,production_changed=False,output_sha256=dump(w/(name+".jsonl.gz"),out))
    (w/(name+"-receipt.json")).write_text(json.dumps(k,indent=2,sort_keys=True)+"\n")
    print(k)
if __name__=="__main__":
    p=ArgumentParser()
    for k in ("work","repo"):
        p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();run(a.work,a.repo)
