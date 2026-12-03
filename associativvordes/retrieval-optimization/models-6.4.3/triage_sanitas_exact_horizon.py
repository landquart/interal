"""Separate live sanitas ancestry, unrelated wording and genuine unknown candidates."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
import gzip,json,re
from inventory_model_frequency_scopes import dump
from expand_complete_sanitas_fr_horizon import PAT,fold

CITED={
 "sanitaire":("confirmed_archive_member_first_lat_sanitas","https://www.dictionnaire-academie.fr/article/A9S0379"),
 "santé":("confirmed_archive_member_first_lat_sanitas","https://www.dictionnaire-academie.fr/article/A9S0401"),
 "sanité":("documented_first_pivot_pending_membership_and_frequency","https://fr.wiktionary.org/wiki/sanit%C3%A9"),
 "sanitariser":("documented_serial_derivative_pending_membership_and_frequency","https://fr.wiktionary.org/wiki/sanitariser"),
 "télésanté":("independent_prefix_not_sanitas_suffix_model","https://fr.wiktionary.org/wiki/t%C3%A9l%C3%A9sant%C3%A9"),
 "sain":("base_lexeme_not_derivative",None),
}
ACRO=re.compile(r"\b(?:sigle|initiales|acronymie|acronyme|abréviation)\b",re.I)
QUOTE=re.compile(r"«[^»]*»|\"[^\"]*\"")
def classify(row):
    w=row["word"]
    if w in CITED:return CITED[w]
    context=[a["historical_context"] for a in row["linked_original_citations"]]
    if not context:return ("no_explicit_ancestry_reopened",None)
    if not re.search(r"san(?:it|t[eé]|i)",fold(w)) and all(ACRO.search(t) for t in context):
        return ("abbreviation_with_no_retained_family_correspondence",None)
    if not re.search(r"san(?:it|t[eé]|i)",fold(w)) and all(not PAT.search(QUOTE.sub("",t)) for t in context):
        return ("term_occurs_only_as_translated_gloss_not_derivation",None)
    if " " in w:
        return ("multiword_or_compound_lexical_identity_separate",None)
    return ("possible_or_incidental_ancestry_needs_exact_morphology",None)

def run(work):
    p=json.loads((work/"sanitas-fr-outer-horizon-receipt.json").read_text())
    b=gzip.decompress((work/"sanitas-fr-outer-horizon-profiles.jsonl.gz").read_bytes())
    if sha256(b).hexdigest()!=p["all_candidate_profiles_sha256"]:raise ValueError("horizon changed")
    out=[]
    for e in map(json.loads,b.splitlines()):
        s,u=classify(e)
        out.append(dict(word=e["word"],formation_exam=s,dictionary=u,observed_numeric_gate=e["safe_frequency_state"],
              F_upper=e["F_upper_research_only"],present_confirmed_archive_scope=e["archive_membership"],
              final_representative=None))
    t=Counter(x["formation_exam"] for x in out)
    r=dict(reviewed_surface_candidates=len(out),classification_outcomes=dict(t),
      positive_first_model_members=[x["word"] for x in out if x["formation_exam"]=="confirmed_archive_member_first_lat_sanitas"],
      archive_scope_leader_in_observed_subset="santé",global_representative=None,
      possible_research_competitors=[x["word"] for x in out if x["formation_exam"].startswith(("documented_first_pivot_pending","documented_serial_derivative_pending"))],
      actual_horizon_incomplete=True,triage_sha256=dump(work/"fr-sanitas-finite-dictionary-triage.jsonl.gz",out),
      approved_memberships_changed=0,production_changed=False)
    (work/"fr-sanitas-finite-dictionary-triage-receipt.json").write_text(json.dumps(r,ensure_ascii=False,indent=2,sort_keys=True)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__);p.add_argument("--work",type=Path,required=True);run(p.parse_args().work)
