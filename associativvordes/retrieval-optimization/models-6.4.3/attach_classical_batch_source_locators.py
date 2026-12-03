"""Measure and reduce repeat dictionary lookups without auto-adjudicating any reading."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path

from bind_direct_archive_formations import POS,normal,readings
from inventory_stage643_exact_remaining_work import locked
from inventory_model_frequency_scopes import dump

LABEL="stage643-classical-batch-source-locators"
PENDING="stage643-classical-donor-review-batches"

def read(w,name,receipt,key):
    return locked(w,name+".jsonl.gz",receipt+".json",key)

def run(work,native):
    batches=read(work,PENDING,PENDING+"-receipt","output_sha256")
    selected={r["scope"]:r for b in batches for r in b["scopes"]}
    scope={r["scope"]:r for r in read(work,"integrated-model-scope-evidence","integrated-model-scope-evidence-receipt","scope_sha256")}
    options={r["archive_id"]:r for r in read(native,"archive-model-article-options","archive-model-article-receipt","uncompressed_sha256")}
    chains={r["archive_id"]:r for r in read(native,"classical-exact-model-route-evidence","classical-model-route-receipt","exact_route_sha256")}
    census={r["archive_id"]:r["status"] for r in read(native,"classical-model-route-census","classical-model-route-receipt","scope_inventory_sha256")}
    over=Counter();out=[]
    for i,r in sorted(selected.items()):
        s,source=scope[i],options[i]
        if (s["family"],s["language"],s["word"],s["lexeme"],s["sense"])!=(source["family"],source["language"],source["word"],source["lexeme"],source["sense"]):
            raise ValueError("inconsistent signed native scope, not a match")
        gloss=normal(s["gloss"] or "")
        category=POS.get(r["archive_pos"].lower())
        loc=[];hits=[]
        for a in source["article_options"]:
            if a["pos"]!=category:continue
            if (a["language"],a["word"])!=(s["language"],s["word"]):
                raise ValueError("native article from another word")
            slots=readings(a)
            if not slots:continue
            exact=[z["slot"] for z in slots if gloss and gloss in {normal(g) for g in z["glosses"]}]
            citation=[a["pin"],a["line"],a["raw_sha256"]]
            loc.append(dict(article=citation,lexical_slots=[z["slot"] for z in slots],literal_archived_gloss_slots=exact))
            hits.extend((citation,k) for k in exact)
        if not source["article_options"]: result="no_exact_native_head_in_pinned_edition"
        elif not loc: result="no_lexical_article_for_archived_part_of_speech"
        elif not hits: result="head_and_POS_available_meaning_mapping_requires_review"
        elif len(hits)>1: result="several_literal_meaning_slots_require_disambiguation"
        else:
            result="one_literal_meaning_slot"
        chain=chains.get(i)
        ancestry=census[i]
        if chain:
            if len(hits)!=1 or chain["model_assigned"] or chain["membership_changed"]:raise ValueError("invalid native chain authority")
            a,k=hits[0]
            if [a[0],a[1],k,a[2]]!=chain["native_locus"]:raise ValueError("recorded native chain crosses the exact meaning slot")
        over["reading:"+result]+=1
        over["graph:"+ancestry]+=1
        out.append(dict(scope=i,word=s["word"],language=s["language"],family=s["family"],archive_pos=r["archive_pos"],
            lookup_diagnostic=result,pinned_native_articles=loc,graph_diagnostic=ancestry,
            latin_named_heads=chain["latin_mention_sequence"] if chain else [],
            latin_source_loci=[[x["entry"],x["byte_sha256"]] for x in chain["classical_chain"]] if chain else [],
            membership_attested_here=False,model_attested_here=False,frequency_attested_here=False))
    rc=dict(batch_scope_count=len(out),previous_donor_batch_output=json.loads((work/(PENDING+"-receipt.json")).read_text())["output_sha256"],
        reading_and_graph_diagnostics=dict(over),
        not_a_license_to_accept_from_literal_match_alone=True,no_production_change=True,output_sha256=dump(work/(LABEL+".jsonl.gz"),out))
    (work/(LABEL+"-receipt.json")).write_text(json.dumps(rc,sort_keys=True,indent=2)+"\n")
    print(rc)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","native"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    run(a.work,a.native)
