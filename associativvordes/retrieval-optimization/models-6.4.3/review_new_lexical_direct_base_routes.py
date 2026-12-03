"""Bind externally attested direct formations as research leads, not memberships."""
from argparse import ArgumentParser
from collections import Counter
import gzip,json
from hashlib import sha256
from pathlib import Path
from inventory_model_frequency_scopes import dump

# The single shared wordform is linked to a particular ordinary head
# and a directional dictionary entry before any model hypothesis is retained.
REVIEW={
 ("fr","strictement"):("strict","suffix","-ment","https://www.dictionnaire-academie.fr/article/A9S3022",
    "Word is an independent ordinary adverb from the adjective strict; ending alone is not attestation."),
 ("fr","déshériter"):("hériter","prefix","dés-","https://www.dictionnaire-academie.fr/article/A9D1876",
    "The ordinary privative verb is a new prefixed formation of hériter, not the distinct Latin loan exhéréder."),
 ("fr","démesure"):("mesure","prefix","dé-","https://www.cnrtl.fr/etymologie/d%C3%A9mesure",
    "Historical documentation explicitly traces the independent noun to mesure with dé-."),
 ("it","conoscitore"):("conoscere","suffix","-itore","https://www.treccani.it/vocabolario/conoscitore/",
    "Independent agent noun from conoscere, with an older cognoscitore intact in the lexicographic article."),
 ("it","lumeggiare"):("lume","suffix","-eggiare","https://www.treccani.it/vocabolario/lumeggiare/",
    "Independent verbal derivative from the documented family base lume."),
 ("it","lumicino"):("lume","suffix","-icino","https://www.treccani.it/vocabolario/lumicino/",
    "Ordinary diminutive noun explicitly traced to lume, separate from the verbal branch."),
 ("it","strettamente"):("stretto","suffix","-mente","https://www.treccani.it/vocabolario/strettamente_%28Sinonimi-e-Contrari%29/",
    "Direct published morphological analysis of a distinct adverb from stretto I."),
 ("it","strettezza"):("stretto","suffix","-ezza","https://www.treccani.it/vocabolario/strettezza/",
    "Independent noun, formed from stretto I; no extra membership created."),
 ("it","strettoio"):("stretto","suffix","-oio","https://www.treccani.it/vocabolario/strettoio/",
    "Instrument noun derived from stretto I, not a synonym-only association or another model built from strettezza."),
 ("it","tempista"):("tempo","suffix","-ista","https://www.treccani.it/vocabolario/tempista/",
    "The current agent noun goes back to tempo, independent of an earlier suffix in an intuitively similar head."),
}

HOLD={
 ("it","smanacciare"):("https://www.treccani.it/vocabolario/smanacciare/",
    "Treccani documents a pejorative derivation of mano, but the exact scope of the prothetic/prefixal s- is not determined by the Wiktionary suffix template alone."),
 ("fr","arrière-main"):("https://www.dictionnaire-academie.fr/","Potential compound with the independent word arrière; a dictionary prefix template is not decisive."),
 ("en","textmate"):("","The public lookup claims an affix, while the same title is a name and ordinary lexical and chronological support remains incomplete."),
}
def run(work):
    p=json.loads((work/"new-base-routes-after-terminal-form-screen-receipt.json").read_text())
    x=gzip.decompress((work/"new-base-routes-after-terminal-form-screen.jsonl.gz").read_bytes())
    if sha256(x).hexdigest()!=p["output_sha256"]:raise ValueError("wrong filtered scope set")
    c=Counter();out=[];covered=set()
    for a in map(json.loads,x.splitlines()):
        if a["post_lexical_scope_gate"]!="positive_approved_spelling_on_explicit_derivational_edge":continue
        k=(a["language"],a["word"])
        v=REVIEW.get(k)
        if v:
            base,kind,component,url,why=v;covered.add(k)
            direct=[q for line,h,slots,items in a["loci"] for q in items if q[2]==base and q[3]==kind]
            if not direct or {y[-1] for y in a["archive_base_scopes"]}!={base}:
                raise ValueError("wrong lexical or etymological scope")
            # Dictionary verifies direct derivation. The structured source reports
            # a suffix allomorph that can differ in segmentation of the stem vowel.
            state="documentary_direct_candidate_confirmed_not_member"
            first=dict(donor=base,kind=kind,earliest_candidate_component=component,parent_source_items=direct)
        else:
            url,why=HOLD.get(k,("","Additional lexical or historical proof still required."))
            state="needs_separate_first_component_or_current_head_proof";first=None
        c[state]+=1
        out.append(dict(word=a["word"],language=a["language"],family=a["family"],
             exact_base_scope=a["archive_base_scopes"],primary_dictionary=url,proof_status=state,formation_hypothesis=first,
             decision_reason=why,accepted_membership=False,independent_pos_scope_frequency_applied=False,
             representative=None))
    if covered!=REVIEW.keys():raise ValueError("not all reviewed candidates matched to available direction and source")
    r=dict(unbound_positive_explicit_edge_leads=len(out),individual_statuses=dict(c),
           archived_memberships_changed=0,production_changed=False,
           output_sha256=dump(work/"reviewed-new-direct-lexical-base-routes.jsonl.gz",out))
    (work/"reviewed-new-direct-lexical-base-routes-receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__);p.add_argument("--work",type=Path,required=True)
    run(p.parse_args().work)
