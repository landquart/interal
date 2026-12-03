"""Use one exact normalized classical lexical head only when a proven model already pins it."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from pathlib import Path
import json
from inventory_model_frequency_scopes import dump
from audit_classical_source_presentation_gaps import normalized_heads
from audit_remaining_earliest_source_paths import locked
from reopen_classical_model_chains import LS_URL,latin
from verify_english_gcide_first_models import load

# Manuscript variants can supply search hints but never confirm the
# first node of an exact, separately documented modern archived reading.
ALLOWED={"exact_confirmed_archive_scope","prior_owner_working_scope","owner_accepted"}
HOLD={
 "10071":"Earlier corruptibilis and independently negated branch must be distinguished before linking.",
 "10821":"Both reported dialect chains converge; separately verify the lexical chemical reading.",
 "11309":"Different French senses have a Latin versus English recipient route; preserve the exact mismatch until reconciled.",
 "11435":"Two distinct Latin printed heads collapse when the hyphen is removed.",
 "11458":"Two distinct Latin printed heads collapse when the hyphen is removed.",
 "3370":"Two Latin etymon annotations and literal preposition role are not a unique lexical donor.",
 "9137":"Recipient prose documents a French contamination; no mechanical assignment.",
 "9177":"Recipient prose documents a French alteration; no mechanical assignment.",
 "9240":"Contamination-free scope needed for the old 'refer' reading, not generic noun or later report branch.",
}
def run(w,lewis):
    labels="stage643-classical-publisher-presentation-recovery"
    leads=load(w,labels,"private_current_scope_diagnostics_sha256")
    modern=locked(w,"classical-exact-model-route-evidence.jsonl.gz","classical-model-route-receipt.json","exact_route_sha256")
    scopes={a["scope"]:a for a in load(w,"integrated-model-scope-evidence","scope_sha256")}
    verified={a["scope"]:a for a in locked(w,"integrated-model-scope-evidence.jsonl.gz","integrated-model-scope-evidence-receipt.json","scope_sha256").values()}
    if set(verified)!=set(scopes):raise ValueError("archival identities drifted")
    survey=json.loads((w/"integrated-model-scope-evidence-receipt.json").read_text())
    anchors=defaultdict(lambda:defaultdict(set))
    arc=normalized_heads(lewis)
    graph=json.loads((w/"transitive-documented-model-neighbors-receipt.json").read_text())
    for i,model,head,p,evidence in graph["source_linked_historical_prefix_anchors"]:
        a=scopes[i]
        if a["documented_model"]!=model or a["authority"] not in ALLOWED:raise ValueError("earlier prefix key no longer supported")
        sub=model.split(":",4)[-1];component=a["documented_first_component"]
        anchors[a["family"],head][sub,component].add(i)
    out=[]; routes=Counter()
    for h in leads:
        i=h["archive_id"];id=i.rsplit(":",1)[-1];a=scopes[i];b=modern[i]
        if id in HOLD or h["research_state"]!="literal_printed_compound_segment_delimiter" or len(h["candidate_ancient_publisher_loci"])!=1:
            routes["held_review_or_classical_multiple_homographs"]+=1;continue
        if a["authority"] not in ALLOWED or a["role"]=="base" or a.get("owner_derivative_rank_exclusion"):
            routes["retained_archival_authority_is_not_an_eligible_exact_derivative"]+=1;continue
        if (a["word"],a["lexeme"],a["sense"],a["family"],a["language"])!=(h["word"],h["lexeme"],h["sense"],h["family"],h["language"]) or b["native_locus"]!=h["current_native_quote"] or b["status"]!="not_in_exact_classical_edition":
            raise ValueError(("not the same pinned native original reading",id))
        donors=b["latin_mention_sequence"]
        if len(donors)!=1 or donors[0]!=h["native_donor_literal"]:
            routes["more_than_one_or_changed_current_historical_donor"]+=1;continue
        d=donors[0]["key"];candidate=h["candidate_ancient_publisher_loci"][0]
        chosen=arc[d]
        if len(chosen)!=1 or list(chosen.values())[0]!=candidate or latin(candidate[2]).replace("-","")!=d:
            raise ValueError(("modern literal and ancient signed head disagree",id))
        opt=anchors[a["family"],d]
        if len(opt)!=1:
            routes["no_unambiguous_known_exact_family_model_for_ancient_donor"]+=1;continue
        (key,c),source=next(iter(opt.items()))
        if not key.startswith("prefix:") or len(source)<1 or i in source:
            raise ValueError("cannot derive a latent prefix from an inferred or self-declared model")
        m=f"stage643:model:{a['family'].split(':')[-1]}:{a['language']}:{key}"
        if a["documented_model"] not in (None,m):raise ValueError(("different earlier audited model",id))
        if not a["documented_model"]:
            routes["uniquely_documented_same_ancient_lexical_head_and_known_formative_role"]+=1
        out.append(dict(archive_id=i,word=a["word"],language=a["language"],family=a["family"],lexeme=a["lexeme"],sense=a["sense"],
            exact_archive_POS=b["archived_pos"],first_component=c,stable_model=m,
            reference=[["exact_current_historic_chain",b["native_locus"],donors[0]["slot"]],[LS_URL,candidate]],
            independently_reviewed_stable_family_anchor_scopes=sorted(source),
            decision_reason="The exact pinned current reading explicitly names a uniquely printed historical lexical head with an established formative role in the same family. Restoring the publisher's internal hyphen is a lookup correction, not segmentation by appearance.",
            membership_unchanged=True,frequency_transferred=False,production_changed=False))
    n="verified-exact-printed-latin-head-recoveries"
    g=dict(exact_lexical_historical_recoveries=len(out),source_scope_counts=dict(routes),by_language=dict(Counter(x["language"] for x in out)),
      retained_uncertainty=HOLD,preceding_scope_sha256=survey["scope_sha256"],production_changed=False,output_sha256=dump(w/(n+".jsonl.gz"),out))
    (w/(n+"-receipt.json")).write_text(json.dumps(g,sort_keys=True,indent=2)+"\n");print(g)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__);p.add_argument("--work",type=Path,required=True);p.add_argument("--lewis",type=Path,required=True);a=p.parse_args();run(a.work,a.lewis)
