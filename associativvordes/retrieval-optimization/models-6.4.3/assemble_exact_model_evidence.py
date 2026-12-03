"""Join 6.4.3 evidence to immutable family/language/lexeme/sense scopes.

Historical labels, component attestations and exact lexical corpus bounds are
separate. Frequency cannot make a candidate admissible or close an inventory.
"""
from argparse import ArgumentParser
from collections import Counter,defaultdict
import gzip
from hashlib import sha256
import json
from pathlib import Path
from inventory_model_frequency_scopes import BASE_LOCK,MEMBER_LOCK,digest,dump,sql
from model_frequency_proof_gate import bounds,select

BOUND_LANES=(
 ("exact-model-corpus-profiles-2.jsonl.gz","archived_membership","exact_lexeme","exact_sense","documentary_model_component"),
 ("fr-exact-lexeme-model-frequency.jsonl.gz","scope","lexeme","sense","first_component"),
 ("german-exact-case-model-profiles-5.jsonl.gz","scope","lexeme","sense","first_component"),
 ("fr-strig-re-prefix-model-profiles.jsonl.gz","scope",None,"sense","first_independent_prefix"),
 ("fr-regul-ment-model-profiles.jsonl.gz","scope","lexeme","sense","first_component"),
 ("reviewed-typed-exact-lexeme-frequency-profiles.jsonl.gz","scope","lexeme","sense","first_component"),
 ("exact-russian-lexeme-frequency-profiles.jsonl.gz","scope","lexeme","sense","first_component"),
 ("russian-vasmer-classical-frequency-profiles.jsonl.gz","scope","lexeme","sense","first_component"),
 ("russian-subtitle-exact-scoped-frequency-floors.jsonl.gz","scope","lexeme","sense","first_component"),
 ("it-treccani-priority-typed-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("italian-subtitle-exact-plural-noun-frequency.jsonl.gz","scope","lexeme","sense","first_component"),
 ("italian-2018-validated-context-frequency-lanes.jsonl.gz","scope","lexeme","sense","first_component"),
 ("bnc-original-document-lexical-floors.jsonl.gz","scope","lexeme","sense","first_component"),
 ("spanish-dicca-corpus-lexeme-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("german-pfeifer-serial-dlex-scoped-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("italian-treccani-expanded-typed-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("bnc-new-English-lexical-doc-lower-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("bnc-original-frontier-additional-lexical-doc-floors.jsonl.gz","scope","lexeme","sense","first_component"),
 ("bnc-original-supplementary-gcide-floors.jsonl.gz","scope","lexeme","sense","first_component"),
 ("bnc-document-wordform-reconciled-lexical-floors.jsonl.gz","scope","lexeme","sense","first_component"),
 ("bnc-document-participial-supplement-lexical-floors.jsonl.gz","scope","lexeme","sense","first_component"),
 ("three-language-strict-prefix-typed-evidence.jsonl.gz","scope","lexeme","sense","first_component"),
 ("russian-strict-prefix-original-frequency-profiles.jsonl.gz","scope","lexeme","sense","first_component"),
 ("italian-strict-prefix-original-typed-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("bnc-document-strict-prefix-supplement-lexical-floors.jsonl.gz","scope","lexeme","sense","first_component"),
 ("french-source-role-reconciled-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("italian-original-subtitle-frontier-predicate-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("bnc-document-reconciled-serial-source-lexical-floors.jsonl.gz","scope","lexeme","sense","first_component"),
 ("bnc-document-unresolved-English-frontier-floors.jsonl.gz","scope","lexeme","sense","first_component"),
 ("bnc-document-unresolved-English-frontier-floors-plus-disjoint-witnesses.jsonl.gz","scope","lexeme","sense","first_component"),
 ("bnc-document-wordform-reconciled-lexical-floors-plus-disjoint-witnesses.jsonl.gz","scope","lexeme","sense","first_component"),
 ("french-classical-formation-frontier-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("bnc-document-numbered-classical-histories-lexical-floors-plus-disjoint-witnesses.jsonl.gz","scope","lexeme","sense","first_component"),
 ("french-three-prefix-scope-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("italian-three-prefix-scope-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("three-language-concedere-original-typed-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("french-shared-numbered-histories-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("french-contact-lineage-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("french-scrib-explicit-prefix-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("french-cross-recipient-pivots-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("french-natio-inter-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("italian-natio-inter-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("spanish-german-natio-inter-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("russian-natio-inter-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("bnc-document-natio-inter-lexical-floors-plus-disjoint-witnesses.jsonl.gz","scope","lexeme","sense","first_component"),
 ("french-struct-branch-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("italian-struct-branch-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("spanish-german-struct-branch-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("russian-struct-branch-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("bnc-document-struct-branch-lexical-floors-plus-disjoint-witnesses.jsonl.gz","scope","lexeme","sense","first_component"),
 ("french-latin-numbered-and-independent-lexical-branch-cohorts-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("italian-latin-numbered-and-independent-lexical-branch-cohorts-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("spanish-german-latin-numbered-and-independent-lexical-branch-cohorts-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("bnc-document-latin-numbered-and-independent-lexical-branch-cohorts-lexical-floors-plus-disjoint-witnesses.jsonl.gz","scope","lexeme","sense","first_component"),
 ("french-independent-primary-paraphrase-recoveries-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("italian-independent-primary-paraphrase-recoveries-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("spanish-german-independent-primary-paraphrase-recoveries-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("italian-treccani-exact-earlier-donor-role-recoveries-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("french-verified-exact-printed-latin-head-recoveries-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("italian-verified-exact-printed-latin-head-recoveries-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("spanish-german-verified-exact-printed-latin-head-recoveries-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("bnc-document-verified-exact-printed-latin-head-recoveries-lexical-floors-plus-disjoint-witnesses.jsonl.gz","scope","lexeme","sense","first_component"),
 ("spanish-german-pfeifer-independent-named-branch-recoveries-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("italian-treccani-primary-canonical-slug-branches-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("french-verified-independent-segmented-ancient-formations-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("italian-verified-independent-segmented-ancient-formations-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("spanish-german-verified-independent-segmented-ancient-formations-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("russian-verified-independent-segmented-ancient-formations-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("bnc-document-verified-independent-segmented-ancient-formations-lexical-floors-plus-disjoint-witnesses.jsonl.gz","scope","lexeme","sense","first_component"),
 ("spanish-german-independent-german-russian-primary-gloss-branches-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("russian-independent-german-russian-primary-gloss-branches-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("french-classical-dictare-exact-recipient-verbs-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("italian-classical-dictare-exact-recipient-verbs-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("spanish-german-classical-dictare-exact-recipient-verbs-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("bnc-document-dictare-context-guarded-verbal-frequency.jsonl.gz","scope","lexeme","sense","first_component"),
 ("italian-ngml-exact-manutenere-recipient-branches-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("spanish-german-ngml-exact-manutenere-recipient-branches-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("bnc-document-ngml-manutenere-context-guarded-verbal-frequency.jsonl.gz","scope","lexeme","sense","first_component"),
 ("italian-mlw-agenda-exact-lexical-noun-branches-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("spanish-german-mlw-agenda-exact-lexical-noun-branches-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("french-mlw-exact-medieval-recipient-branches-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("italian-mlw-exact-medieval-recipient-branches-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("spanish-german-mlw-exact-medieval-recipient-branches-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("bnc-document-mlw-exact-medieval-recipient-branches-lexical-floors-plus-disjoint-witnesses.jsonl.gz","scope","lexeme","sense","first_component"),
 ("french-georges1913-exact-recipient-branches-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("italian-georges1913-exact-recipient-branches-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("spanish-german-georges1913-exact-recipient-branches-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("bnc-document-georges1913-exact-recipient-branches-lexical-floors-plus-disjoint-witnesses.jsonl.gz","scope","lexeme","sense","first_component"),
 ("italian-gaffiot1934-exact-recipient-branches-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("spanish-german-gaffiot1934-exact-recipient-branches-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("bnc-document-gaffiot1934-exact-recipient-branches-lexical-floors-plus-disjoint-witnesses.jsonl.gz","scope","lexeme","sense","first_component"),
 ("french-medieval-independent-grouped-branch-recoveries-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("italian-medieval-independent-grouped-branch-recoveries-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("spanish-german-medieval-independent-grouped-branch-recoveries-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("russian-medieval-independent-grouped-branch-recoveries-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("bnc-document-medieval-independent-grouped-branch-recoveries-lexical-floors-plus-disjoint-witnesses.jsonl.gz","scope","lexeme","sense","first_component"),
 ("french-owner-exact-model-decisions-20261203-formations-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("bnc-document-owner-exact-model-decisions-20261203-formations-lexical-floors-plus-disjoint-witnesses.jsonl.gz","scope","lexeme","sense","first_component"),
 ("spanish-german-cross-recipient-pivots-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("russian-cross-recipient-pivots-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("bnc-document-cross-recipient-pivots-lexical-floors-plus-disjoint-witnesses.jsonl.gz","scope","lexeme","sense","first_component"),
 ("italian-scrib-explicit-prefix-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("spanish-german-scrib-explicit-prefix-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("russian-scrib-explicit-prefix-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("bnc-document-scrib-explicit-prefix-lexical-floors-plus-disjoint-witnesses.jsonl.gz","scope","lexeme","sense","first_component"),
 ("italian-contact-lineage-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("spanish-german-contact-lineage-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("russian-contact-lineage-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("bnc-document-contact-lineage-lexical-floors-plus-disjoint-witnesses.jsonl.gz","scope","lexeme","sense","first_component"),
 ("italian-shared-numbered-histories-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("spanish-german-shared-numbered-histories-original-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("italian-unresolved-original-frequency-profiles.jsonl.gz","scope","lexeme","sense","first_component"),
 ("three-language-old-frequency-frontier-typed-evidence.jsonl.gz","scope","lexeme","sense","first_component"),
 ("italian-original-subtitle-frontier-noun-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("french-tlfi-full-original-lexeme-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("french-shared-classical-original-lexical-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("french-original-parent-and-serial-typed-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("french-extended-verified-latin-bridge-typed-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("italian-shared-classical-original-lexical-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("german-shared-classical-original-lexical-frequencies.jsonl.gz","scope","lexeme","sense","first_component"),
 ("spanish-single-lexical-head-original-corpus-bounds.jsonl.gz","scope","lexeme","sense","first_component"),
 ("french-single-head-original-book-frequency.jsonl.gz","scope","lexeme","sense","first_component"),
 ("corpes-incrementar-single-verb-frequency.jsonl.gz","scope","lexeme","sense","first_component"),
)

# Language-specific documentary controls, not suffix extraction rules.
EN_CONTROLS={
 "1780":("anim","animation","-ation:process","https://www.oxfordlearnersdictionaries.com/definition/english/animation",
   "Latin animatio is the process noun from animare; the verbal theme is not a different meaningful model."),
 "1784":("anim","animator","-ator:agent","https://www.merriam-webster.com/dictionary/animator",
   "The specific cartoon creator is the agent of animate, not the name of the resulting action."),
 "4277":("flex","flexible","-ibil(is)","https://www.merriam-webster.com/dictionary/flexible",
   "Latin flexibilis supplies the first adjective formation from flectere/flexus."),
 "4278":("flex","flexibility","-ibil(is)","https://www.merriam-webster.com/dictionary/flexibility",
   "Flexibilitas continues flexibilis; the abstract noun ending is a later step."),
}

def read_rows(work,name):
    return [json.loads(s) for s in gzip.decompress((work/name).read_bytes()).splitlines()]

def same_scope(original, family,language,word,lexeme,sense,authorized_family):
    return (authorized_family,original["language"],original["word"],original["lexeme"],original["sense"])==(
        family,language,word,lexeme,sense)

def frequency_hull(rows):
    # Intersection is safe for repeated observations of the very same scoped
    # lexeme, with the same locked source configuration; raise on incompatibility.
    intervals=[bounds(r["F"]) for r in rows]
    if not intervals:return None
    interval=[max(lo for lo,_ in intervals),min(hi for _,hi in intervals)]
    if interval[0]>interval[1]+1e-12:raise ValueError("exact lexical frequency proofs disagree")
    return interval

def run(work,base,member):
    if (digest(base),digest(member))!=(BASE_LOCK,MEMBER_LOCK):raise ValueError("input archive changed")
    archive={}; prior_work=set()
    with sql(base) as d,sql(member) as m:
        for i,f,l,w,x,s,role,key,state,doc in d.execute("""SELECT id,family,language,word,lexeme_id,sense_id,
             role,model_id,status,payload FROM archival_diagnostic"""):
            archive[i]=dict(family=f,language=l,word=w,lexeme=x,sense=s,role=role,old_model=key,
                            old_status=state,gloss=json.loads(doc).get("gloss"))
        prior_work.update(d.execute("SELECT family_id,language,word,lexeme_id,sense_id FROM owner_confirmed_membership"))
        confirmed=set()
        for f,l,w,x,s in m.execute("""SELECT x.family,x.language,x.word,x.lexeme,x.sense
          FROM development_archive_crosswalk x JOIN archive_evidence a ON a.id=x.archive_id
          WHERE x.linkage IN ('exact_archival_scope','exact_archival_scope_with_editorial_note')
          AND a.archive_status='confirmed'"""):
            confirmed.add((f,l,w,x,s))
        owner={}
        for i,f,l,w,x,s,v,reason in m.execute("""SELECT a.id,a.target_family,a.language,a.word,a.lexeme,a.sense,o.verdict,o.reason_code
          FROM owner_boundary_resolution o JOIN archived_boundary_evidence a ON a.id=o.id"""):
            if not same_scope(archive[i],f,l,w,x,s,f):raise ValueError("owner identity mismatch")
            owner[i]=dict(family=f,decision=v,reason=reason)

    forms=defaultdict(list);lexical=defaultdict(list);pos_evidence=defaultdict(list)
    old=read_rows(work,"archival-model-scopes-4362.jsonl.gz")
    development_slots={r["id"] for g in old for r in g["archive_scope_rows"] if r["input_partition"]=="development"}
    seen_links=set()
    signed_extensions={
        "italian-registry-extension-treccani-working-bridges":(
            {"it":("noun","https://www.treccani.it/vocabolario/")},None),
        "registry-extension-carnivorus-exact-recipient-readings":(
            {"en":("noun","https://www.ahdictionary.com/word/search.html?q="),
             "fr":("adj","https://www.dictionnaire-academie.fr/article/"),
             "it":("adj","https://www.treccani.it/vocabolario/")},
            ["n6841","3608fe92a92f7d62d845761aceba0999510bc6b2a4412d009bdac2593b03ac4e"]),
        "registry-extension-panarium-exact-recipient-readings":(
            {"en":("noun","https://www.ahdictionary.com/word/search.html?q="),
             "fr":("noun","https://www.cnrtl.fr/etymologie/")},
            ["n33588","cd10126235925cafa28d3e2b2d641ed7d852ff04217b0015ddd777b8315867a5"]),
    }
    for name in ("pan-reopened-exact-archival-development-bridges",*signed_extensions):
        proof_bytes=gzip.decompress((work/(name+".jsonl.gz")).read_bytes())
        proof_receipt=json.loads((work/(name+"-receipt.json")).read_text())
        if sha256(proof_bytes).hexdigest()!=proof_receipt["output_sha256"] or not proof_receipt["validated_old_archive_links_only"]:
            raise ValueError("archive companion bridge evidence changed")
        checked_before=len(seen_links)
        with sql(base) as archive_db,sql(member) as source_db:
            for q in map(json.loads,proof_bytes.splitlines()):
                i=q["archive_id"];a=archive[i]
                exact=(q["family"],q["language"],q["word"],q["lexeme"],q["sense"])
                if (i not in development_slots or i in owner or i in seen_links or exact in confirmed or
                    not same_scope(a,*exact,a["family"]) or a["old_model"]!=q["old_model"] or a["gloss"]!=q["archive_gloss"] or
                    a["role"]=="base" or not q["old_archive_working_membership_recovered"] or not q["membership_unchanged"] or
                    q["frequency_transferred"] or q["production_changed"] or q["partition"]!="development"):
                    raise ValueError("bridge does not recover an exact existing development scope")
                txt,=archive_db.execute("SELECT payload FROM archival_diagnostic WHERE id=? AND split='development'",(i,)).fetchone()
                payload=json.loads(txt)
                if (payload["source_status"],payload["status"],payload["scientific_label"])!=("confirmed","working_included",None):
                    raise ValueError("archive bridge would create a new division or membership")
                tr,source=q["reference"]
                pin,line,slot,raw_hash=source
                if name=="pan-reopened-exact-archival-development-bridges":
                    source_rows=source_db.execute("""SELECT source_json FROM extended_article_reading WHERE exact_family=? AND language=? AND word=?
                         AND archive_sha=? AND line=? AND slot=? AND status='confirmed_documentary_current_correspondence'""",(*exact[:3],pin,line,slot)).fetchall()
                    if len(source_rows)!=1:raise ValueError("missing equally scoped confirmed dictionary article")
                    source_doc=json.loads(source_rows[0][0])
                    desc=dict(archive_sha256=pin,line=line,pos=q["exact_archive_POS"],raw_sha256=raw_hash,slot=slot)
                    if source_doc["exact_verified_slots"]!=[desc] or source_doc["independent_reference"]!=tr[0] or source_doc["canonical_membership_changed"]:
                        raise ValueError("the linkage would replace evidence with a name-only guess")
                else:
                    registry=q["original_registry_row"]
                    receipt_source="1d6a5c2e73fcf956889428cb0e6e2d5dd1dba59837b3b5a2d172e70d098f5c72"
                    approved_publishers,locus=signed_extensions[name]
                    required_pos,url_prefix=approved_publishers.get(a["language"],(None,None))
                    if locus and (q["shared_classical_reference"][1:]!=locus or proof_receipt["shared_historical_checks_performed"]!=1):
                        raise ValueError("classical recipient bridge does not carry its exact historical source")
                    if (proof_receipt.get("registry_sha256")!=receipt_source or not q["independent_publisher_exact_sense_and_native_chain"]
                        or registry[0]!="f625f330fa740c088f0c894cfeff4a124d5c5f1ed6be82dcdd74cec4c7e8d4d7"
                        or not isinstance(registry[1],int) or len(registry[2])!=64
                        or not url_prefix or not tr[0].startswith(url_prefix) or len(tr[1])!=64
                        or not isinstance(line,int) or slot!=0 or len(raw_hash)!=64 or len(pin)!=64
                        or q["exact_archive_POS"]!=required_pos
                        or source_db.execute("SELECT COUNT(*) FROM archive_evidence WHERE CAST(id AS INTEGER)>=?",(int(i.rsplit(":",1)[1]),)).fetchone()[0]):
                        raise ValueError("the linkage lacks an exact publisher/article proof in the signed registry extension")
                seen_links.add(i);confirmed.add(exact)
                forms[i].append(dict(lane=name+".jsonl.gz",component=q["first_component"],stable_model=q["stable_model"],
                                     source=q["reference"]+([q["shared_classical_reference"]] if q.get("shared_classical_reference") else []),
                                     explanation="Restored exact archived link from an independently verified reopened source article."))
        if len(seen_links)-checked_before!=proof_receipt["exact_previous_development_links_restored"]:
            raise ValueError("archive companion linkage count drift")
    for settings in BOUND_LANES:
        name,scope,lid,sid,first=settings
        if name in {"bnc-original-document-lexical-floors.jsonl.gz","spanish-dicca-corpus-lexeme-frequencies.jsonl.gz",
                    "german-pfeifer-serial-dlex-scoped-frequencies.jsonl.gz","italian-treccani-expanded-typed-frequencies.jsonl.gz","bnc-new-English-lexical-doc-lower-frequencies.jsonl.gz", "bnc-original-frontier-additional-lexical-doc-floors.jsonl.gz","french-tlfi-full-original-lexeme-frequencies.jsonl.gz",
                    "french-shared-classical-original-lexical-frequencies.jsonl.gz","italian-shared-classical-original-lexical-frequencies.jsonl.gz",
                    "bnc-original-supplementary-gcide-floors.jsonl.gz",
                    "bnc-document-wordform-reconciled-lexical-floors.jsonl.gz",
                    "bnc-document-participial-supplement-lexical-floors.jsonl.gz",
                    "three-language-strict-prefix-typed-evidence.jsonl.gz",
                    "russian-strict-prefix-original-frequency-profiles.jsonl.gz",
                    "italian-strict-prefix-original-typed-frequencies.jsonl.gz",
                    "bnc-document-strict-prefix-supplement-lexical-floors.jsonl.gz",
                    "french-source-role-reconciled-original-frequencies.jsonl.gz",
                    "italian-original-subtitle-frontier-predicate-frequencies.jsonl.gz",
                    "bnc-document-reconciled-serial-source-lexical-floors.jsonl.gz",
                    "bnc-document-unresolved-English-frontier-floors.jsonl.gz",
                    "bnc-document-unresolved-English-frontier-floors-plus-disjoint-witnesses.jsonl.gz",
                    "bnc-document-wordform-reconciled-lexical-floors-plus-disjoint-witnesses.jsonl.gz",
                    "french-classical-formation-frontier-original-frequencies.jsonl.gz",
                    "bnc-document-numbered-classical-histories-lexical-floors-plus-disjoint-witnesses.jsonl.gz",
                    "french-three-prefix-scope-original-frequencies.jsonl.gz",
                    "italian-three-prefix-scope-original-frequencies.jsonl.gz",
                    "three-language-concedere-original-typed-frequencies.jsonl.gz",
                    "french-shared-numbered-histories-original-frequencies.jsonl.gz",
                    "french-contact-lineage-original-frequencies.jsonl.gz",
                    "french-scrib-explicit-prefix-original-frequencies.jsonl.gz",
                    "french-cross-recipient-pivots-original-frequencies.jsonl.gz",
                    "french-natio-inter-original-frequencies.jsonl.gz",
                    "italian-natio-inter-original-frequencies.jsonl.gz",
                    "spanish-german-natio-inter-original-frequencies.jsonl.gz",
                    "russian-natio-inter-original-frequencies.jsonl.gz",
                    "bnc-document-natio-inter-lexical-floors-plus-disjoint-witnesses.jsonl.gz",
                    "french-struct-branch-original-frequencies.jsonl.gz",
                    "italian-struct-branch-original-frequencies.jsonl.gz",
                    "spanish-german-struct-branch-original-frequencies.jsonl.gz",
                    "russian-struct-branch-original-frequencies.jsonl.gz",
                    "bnc-document-struct-branch-lexical-floors-plus-disjoint-witnesses.jsonl.gz",
                    "french-latin-numbered-and-independent-lexical-branch-cohorts-original-frequencies.jsonl.gz",
                    "italian-latin-numbered-and-independent-lexical-branch-cohorts-original-frequencies.jsonl.gz",
                    "spanish-german-latin-numbered-and-independent-lexical-branch-cohorts-original-frequencies.jsonl.gz",
                    "bnc-document-latin-numbered-and-independent-lexical-branch-cohorts-lexical-floors-plus-disjoint-witnesses.jsonl.gz",
                    "french-independent-primary-paraphrase-recoveries-original-frequencies.jsonl.gz",
                    "italian-independent-primary-paraphrase-recoveries-original-frequencies.jsonl.gz",
                    "spanish-german-independent-primary-paraphrase-recoveries-original-frequencies.jsonl.gz",
                    "italian-treccani-exact-earlier-donor-role-recoveries-original-frequencies.jsonl.gz",
                    "french-verified-exact-printed-latin-head-recoveries-original-frequencies.jsonl.gz",
                    "italian-verified-exact-printed-latin-head-recoveries-original-frequencies.jsonl.gz",
                    "spanish-german-verified-exact-printed-latin-head-recoveries-original-frequencies.jsonl.gz",
                    "bnc-document-verified-exact-printed-latin-head-recoveries-lexical-floors-plus-disjoint-witnesses.jsonl.gz",
                    "spanish-german-pfeifer-independent-named-branch-recoveries-original-frequencies.jsonl.gz",
                    "italian-treccani-primary-canonical-slug-branches-original-frequencies.jsonl.gz",
                    "french-verified-independent-segmented-ancient-formations-original-frequencies.jsonl.gz",
                    "italian-verified-independent-segmented-ancient-formations-original-frequencies.jsonl.gz",
                    "spanish-german-verified-independent-segmented-ancient-formations-original-frequencies.jsonl.gz",
                    "russian-verified-independent-segmented-ancient-formations-original-frequencies.jsonl.gz",
                    "bnc-document-verified-independent-segmented-ancient-formations-lexical-floors-plus-disjoint-witnesses.jsonl.gz",
                    "spanish-german-independent-german-russian-primary-gloss-branches-original-frequencies.jsonl.gz",
                    "russian-independent-german-russian-primary-gloss-branches-original-frequencies.jsonl.gz",
                    "french-classical-dictare-exact-recipient-verbs-original-frequencies.jsonl.gz",
                    "italian-classical-dictare-exact-recipient-verbs-original-frequencies.jsonl.gz",
                    "spanish-german-classical-dictare-exact-recipient-verbs-original-frequencies.jsonl.gz",
                    "bnc-document-dictare-context-guarded-verbal-frequency.jsonl.gz",
                    "italian-ngml-exact-manutenere-recipient-branches-original-frequencies.jsonl.gz",
                    "spanish-german-ngml-exact-manutenere-recipient-branches-original-frequencies.jsonl.gz",
                    "bnc-document-ngml-manutenere-context-guarded-verbal-frequency.jsonl.gz",
                    "italian-mlw-agenda-exact-lexical-noun-branches-original-frequencies.jsonl.gz",
                    "spanish-german-mlw-agenda-exact-lexical-noun-branches-original-frequencies.jsonl.gz",
                    "french-mlw-exact-medieval-recipient-branches-original-frequencies.jsonl.gz",
                    "italian-mlw-exact-medieval-recipient-branches-original-frequencies.jsonl.gz",
                    "spanish-german-mlw-exact-medieval-recipient-branches-original-frequencies.jsonl.gz",
                    "bnc-document-mlw-exact-medieval-recipient-branches-lexical-floors-plus-disjoint-witnesses.jsonl.gz",
                    "french-georges1913-exact-recipient-branches-original-frequencies.jsonl.gz",
                    "italian-georges1913-exact-recipient-branches-original-frequencies.jsonl.gz",
                    "spanish-german-georges1913-exact-recipient-branches-original-frequencies.jsonl.gz",
                    "bnc-document-georges1913-exact-recipient-branches-lexical-floors-plus-disjoint-witnesses.jsonl.gz",
                    "italian-gaffiot1934-exact-recipient-branches-original-frequencies.jsonl.gz",
                    "spanish-german-gaffiot1934-exact-recipient-branches-original-frequencies.jsonl.gz",
                    "bnc-document-gaffiot1934-exact-recipient-branches-lexical-floors-plus-disjoint-witnesses.jsonl.gz",
                    "french-medieval-independent-grouped-branch-recoveries-original-frequencies.jsonl.gz",
                    "italian-medieval-independent-grouped-branch-recoveries-original-frequencies.jsonl.gz",
                    "spanish-german-medieval-independent-grouped-branch-recoveries-original-frequencies.jsonl.gz",
                    "russian-medieval-independent-grouped-branch-recoveries-original-frequencies.jsonl.gz",
                    "bnc-document-medieval-independent-grouped-branch-recoveries-lexical-floors-plus-disjoint-witnesses.jsonl.gz",
                    "french-owner-exact-model-decisions-20261203-formations-original-frequencies.jsonl.gz",
                    "bnc-document-owner-exact-model-decisions-20261203-formations-lexical-floors-plus-disjoint-witnesses.jsonl.gz",
                    "spanish-german-cross-recipient-pivots-original-frequencies.jsonl.gz",
                    "russian-cross-recipient-pivots-original-frequencies.jsonl.gz",
                    "bnc-document-cross-recipient-pivots-lexical-floors-plus-disjoint-witnesses.jsonl.gz",
                    "italian-scrib-explicit-prefix-original-frequencies.jsonl.gz",
                    "spanish-german-scrib-explicit-prefix-original-frequencies.jsonl.gz",
                    "russian-scrib-explicit-prefix-original-frequencies.jsonl.gz",
                    "bnc-document-scrib-explicit-prefix-lexical-floors-plus-disjoint-witnesses.jsonl.gz",
                    "italian-contact-lineage-original-frequencies.jsonl.gz",
                    "spanish-german-contact-lineage-original-frequencies.jsonl.gz",
                    "russian-contact-lineage-original-frequencies.jsonl.gz",
                    "bnc-document-contact-lineage-lexical-floors-plus-disjoint-witnesses.jsonl.gz",
                    "italian-shared-numbered-histories-original-frequencies.jsonl.gz",
                    "spanish-german-shared-numbered-histories-original-frequencies.jsonl.gz",
                    "italian-unresolved-original-frequency-profiles.jsonl.gz",
                    "three-language-old-frequency-frontier-typed-evidence.jsonl.gz",
                    "italian-original-subtitle-frontier-noun-frequencies.jsonl.gz",
                    "french-extended-verified-latin-bridge-typed-frequencies.jsonl.gz",
                    "spanish-single-lexical-head-original-corpus-bounds.jsonl.gz",
                    "french-single-head-original-book-frequency.jsonl.gz",
                    "corpes-incrementar-single-verb-frequency.jsonl.gz",
                    "german-shared-classical-original-lexical-frequencies.jsonl.gz","french-original-parent-and-serial-typed-frequencies.jsonl.gz"}:
            receipt=name.removesuffix(".jsonl.gz")+"-receipt.json"
            bnc_check=json.loads((work/receipt).read_text())
            bnc_raw=gzip.decompress((work/name).read_bytes())
            if sha256(bnc_raw).hexdigest()!=bnc_check["output_sha256"]:
                raise ValueError("original lexical corpus evidence changed: "+name)
        for x in read_rows(work,name):
            i=x[scope]; a=archive[i]
            if x["F"] is None:continue
            lex=x[lid] if lid else a["lexeme"]
            if not same_scope(a,x["family"],x.get("language","fr" if name in {"fr-strig-re-prefix-model-profiles.jsonl.gz","fr-regul-ment-model-profiles.jsonl.gz"} else None),x["word"],lex,x[sid],
                               owner[i]["family"] if i in owner else a["family"]):
                raise ValueError(f"lexical frequency evidence joined to another reading: {name} {i}")
            fields=[k for k in ("lexeme_ipm_by_source","ipm_by_source","all_approved_source_bounds",
                                "sources_ipm","lexeme_frequency_observations") if k in x]
            if len(fields)!=1:raise ValueError("corpus observation field missing")
            lexical[i].append(dict(lane=name,F=x["F"],source_intervals=x[fields[0]],model=x.get("model")))
            forms[i].append(dict(lane=name,component=x[first],stable_model=x.get("model"),
                                 source=x.get("source",x.get("reference",x.get("dictionary",x.get("dictionary_refs"))))))
    for name,fld,state_field,source_field in (
        ("reviewed-first-model-formations-13.jsonl.gz","first_documented_component","review_status","additional_named_source"),
        ("reviewed-corroborated-formations-18.jsonl.gz","first_component","model_status","dictionary_reference"),
    ):
        for x in read_rows(work,name):
            i=x["archive_id"];a=archive[i]
            if not same_scope(a,x["family"],x["language"],x["word"],x["lexeme"],x["sense"],a["family"]):
                raise ValueError(f"formation joined to another reading: {name} {i}")
            if x[fld]:
                forms[i].append(dict(lane=name,component=x[fld],stable_model=None,source=x.get(source_field)))
    for historic_name,historic_receipt_name in (
          ("certified-classical-first-formations.jsonl.gz","certified-classical-first-formations-receipt.json"),
          ("localized-classical-first-formations.jsonl.gz","localized-classical-first-formations-receipt.json"),
          ("romance-classical-first-formations.jsonl.gz","romance-classical-first-formations-receipt.json"),
          ("reviewed-localized-direct-native-formations.jsonl.gz","reviewed-localized-direct-native-formations-receipt.json"),
          ("spanish-competitive-historical-models.jsonl.gz","spanish-competitive-historical-models-receipt.json"),
          ("reviewed-reverse-base-formations.jsonl.gz","reviewed-reverse-base-formations-receipt.json"),
          ("reviewed-italian-pronominal-models.jsonl.gz","reviewed-italian-pronominal-models-receipt.json"),
          ("german-ag-historical-branches.jsonl.gz","german-ag-historical-branches-receipt.json"),
          ("german-historical-prefix-lanes.jsonl.gz","german-historical-prefix-lanes-receipt.json"),
          ("spanish-nutritivo-documentary-lane.jsonl.gz","spanish-nutritivo-documentary-lane-receipt.json"),
          ("german-pfeifer-priority-prefix-proofs.jsonl.gz","german-pfeifer-priority-prefix-proofs-receipt.json"),
          ("german-pfeifer-priority-suffix-proofs.jsonl.gz","german-pfeifer-priority-suffix-proofs-receipt.json"),
          ("reconciled-documentary-model-keys.jsonl.gz","reconciled-documentary-model-keys-receipt.json"),
          ("fr-tlfi-priority-classical-chains.jsonl.gz","fr-tlfi-priority-classical-chains-receipt.json"),
          ("pfeifer-section-attested-serial-models.jsonl.gz","pfeifer-section-attested-serial-models-receipt.json"),
          ("russian-vasmer-classical-formation-chains.jsonl.gz","russian-vasmer-classical-formation-chains-receipt.json"),
          ("it-treccani-priority-early-formations.jsonl.gz","it-treccani-priority-early-formations-receipt.json"),
          ("fr-tlfi-expanded-early-models.jsonl.gz","fr-tlfi-expanded-early-models-receipt.json"),
          ("fr-tlfi-declared-base-suffix-models.jsonl.gz","fr-tlfi-declared-base-suffix-models-receipt.json"),
          ("english-gcide-attested-first-models.jsonl.gz","english-gcide-attested-first-models-receipt.json"),
          ("english-gcide-supplementary-first-models.jsonl.gz","english-gcide-supplementary-first-models-receipt.json"),
          ("english-shared-latin-verified-bridges.jsonl.gz","english-shared-latin-verified-bridges-receipt.json"),
          ("exact-classical-participle-parent-bridges.jsonl.gz","exact-classical-participle-parent-bridges-receipt.json"),
          ("known-classical-prefix-direct-archived-scopes.jsonl.gz","known-classical-prefix-direct-archived-scopes-receipt.json"),
          ("independently-reviewed-source-role-model-deltas.jsonl.gz","independently-reviewed-source-role-model-deltas-receipt.json"),
          ("verified-serial-second-wave-archive-histories.jsonl.gz","verified-serial-second-wave-archive-histories-receipt.json"),
          ("verified-second-wave-independent-prefix-histories.jsonl.gz","verified-second-wave-independent-prefix-histories-receipt.json"),
          ("french-classical-formation-frontier-reconciled.jsonl.gz","french-classical-formation-frontier-reconciled-receipt.json"),
          ("three-publisher-prefix-history-proofs.jsonl.gz","three-publisher-prefix-history-proofs-receipt.json"),
          ("classical-numbered-ancestor-roles.jsonl.gz","classical-numbered-ancestor-roles-receipt.json"),
          ("verified-concedere-classical-prefix-roles.jsonl.gz","verified-concedere-classical-prefix-roles-receipt.json"),
          ("multilingual-shared-numbered-ancestor-histories.jsonl.gz","multilingual-shared-numbered-ancestor-histories-receipt.json"),
          ("contactus-contagio-shared-first-history.jsonl.gz","contactus-contagio-shared-first-history-receipt.json"),
          ("scrib-explicit-prefix-recipient-histories.jsonl.gz","scrib-explicit-prefix-recipient-histories-receipt.json"),
          ("cross-recipient-pinned-latent-classical-pivots.jsonl.gz","cross-recipient-pinned-latent-classical-pivots-receipt.json"),
          ("natio-and-inter-exact-scope-models.jsonl.gz","natio-and-inter-exact-scope-models-receipt.json"),
          ("structura-independent-historical-branch-scopes.jsonl.gz","structura-independent-historical-branch-scopes-receipt.json"),
          ("latin-numbered-and-independent-lexical-branch-cohorts.jsonl.gz","latin-numbered-and-independent-lexical-branch-cohorts-receipt.json"),
          ("independent-primary-paraphrase-recoveries.jsonl.gz","independent-primary-paraphrase-recoveries-receipt.json"),
          ("treccani-exact-earlier-donor-role-recoveries.jsonl.gz","treccani-exact-earlier-donor-role-recoveries-receipt.json"),
          ("verified-exact-printed-latin-head-recoveries.jsonl.gz","verified-exact-printed-latin-head-recoveries-receipt.json"),
          ("pfeifer-independent-named-branch-recoveries.jsonl.gz","pfeifer-independent-named-branch-recoveries-receipt.json"),
          ("treccani-primary-canonical-slug-branches.jsonl.gz","treccani-primary-canonical-slug-branches-receipt.json"),
          ("verified-independent-segmented-ancient-formations.jsonl.gz","verified-independent-segmented-ancient-formations-receipt.json"),
          ("independent-german-russian-primary-gloss-branches.jsonl.gz","independent-german-russian-primary-gloss-branches-receipt.json"),
          ("classical-dictare-exact-recipient-verbs.jsonl.gz","classical-dictare-exact-recipient-verbs-receipt.json"),
          ("congressus-shared-classical-assembly-noun-branches.jsonl.gz","congressus-shared-classical-assembly-noun-branches-receipt.json"),
          ("aspectus-numbered-noun-recipient-branches.jsonl.gz","aspectus-numbered-noun-recipient-branches-receipt.json"),
          ("manufactura-medieval-compound-recipient-branches.jsonl.gz","manufactura-medieval-compound-recipient-branches-receipt.json"),
          ("factura-distinct-early-nominal-recipient-branches.jsonl.gz","factura-distinct-early-nominal-recipient-branches-receipt.json"),
          ("factor-classical-agent-noun-recipient-branches.jsonl.gz","factor-classical-agent-noun-recipient-branches-receipt.json"),
          ("factum-distinct-substantivized-recipient-nouns.jsonl.gz","factum-distinct-substantivized-recipient-nouns-receipt.json"),
          ("mortifico-death-compound-recipient-branches.jsonl.gz","mortifico-death-compound-recipient-branches-receipt.json"),
          ("vivifico-life-compound-recipient-branches.jsonl.gz","vivifico-life-compound-recipient-branches-receipt.json"),
          ("mortificar-spanish-anatomical-early-compound.jsonl.gz","mortificar-spanish-anatomical-early-compound-receipt.json"),
          ("dent-two-classical-compound-recipient-branches.jsonl.gz","dent-two-classical-compound-recipient-branches-receipt.json"),
          ("dentitio-and-dentiste-exact-recipient-readings.jsonl.gz","dentitio-and-dentiste-exact-recipient-readings-receipt.json"),
          ("sonata-substantivized-music-recipient-nouns.jsonl.gz","sonata-substantivized-music-recipient-nouns-receipt.json"),
          ("intervallum-classical-spacing-recipient-nouns.jsonl.gz","intervallum-classical-spacing-recipient-nouns-receipt.json"),
          ("vocabulum-naming-and-vocabulary-recipient-nouns.jsonl.gz","vocabulum-naming-and-vocabulary-recipient-nouns-receipt.json"),
          ("vivarium-lexicalized-place-recipient-nouns.jsonl.gz","vivarium-lexicalized-place-recipient-nouns-receipt.json"),
          ("modestus-exact-measure-adjective-recipients.jsonl.gz","modestus-exact-measure-adjective-recipients-receipt.json"),
          ("unanimus-one-mind-compound-recipients.jsonl.gz","unanimus-one-mind-compound-recipients-receipt.json"),
          ("monoculus-optical-recipient-nouns.jsonl.gz","monoculus-optical-recipient-nouns-receipt.json"),
          ("ngml-exact-manutenere-recipient-branches.jsonl.gz","ngml-exact-manutenere-recipient-branches-receipt.json"),
          ("mlw-agenda-exact-lexical-noun-branches.jsonl.gz","mlw-agenda-exact-lexical-noun-branches-receipt.json"),
          ("mlw-exact-medieval-recipient-branches.jsonl.gz","mlw-exact-medieval-recipient-branches-receipt.json"),
          ("georges1913-exact-recipient-branches.jsonl.gz","georges1913-exact-recipient-branches-receipt.json"),
          ("priority-located-formation-paths.jsonl.gz","priority-located-formation-paths-receipt.json"),
          ("direct-priority-same-reading-cohort.jsonl.gz","direct-priority-same-reading-cohort-receipt.json"),
          ("shared-injuria-and-clamor-exact-english-readings.jsonl.gz","shared-injuria-and-clamor-exact-english-readings-receipt.json"),
          ("italian-corpulenza-insignia-exact-readings.jsonl.gz","italian-corpulenza-insignia-exact-readings-receipt.json"),
          ("latin-memory-measure-and-civic-exact-readings.jsonl.gz","latin-memory-measure-and-civic-exact-readings-receipt.json"),
          ("scots-assessment-and-spanish-laughable-readings.jsonl.gz","scots-assessment-and-spanish-laughable-readings-receipt.json"),
          ("excess-excedo-numbered-boundary-noun.jsonl.gz","excess-excedo-numbered-boundary-noun-receipt.json"),
          ("contract-and-eruption-numbered-readings.jsonl.gz","contract-and-eruption-numbered-readings-receipt.json"),
          ("scriptum-shared-nominal-branches.jsonl.gz","scriptum-shared-nominal-branches-receipt.json"),
          ("english-exact-pay-present-inheritance.jsonl.gz","english-exact-pay-present-inheritance-receipt.json"),
          ("corporo-interruptus-solitas-exact-readings.jsonl.gz","corporo-interruptus-solitas-exact-readings-receipt.json"),
          ("facilis-magnificus-donum-romance-recipients.jsonl.gz","facilis-magnificus-donum-romance-recipients-receipt.json"),
          ("fr-it-exact-purpose-law-and-sign-readings.jsonl.gz","fr-it-exact-purpose-law-and-sign-readings-receipt.json"),
          ("gratifico-english-whole-group-readings.jsonl.gz","gratifico-english-whole-group-readings-receipt.json"),
          ("sensus-english-whole-group-readings.jsonl.gz","sensus-english-whole-group-readings-receipt.json"),
          ("mirabilis-exact-spelling-variant-readings.jsonl.gz","mirabilis-exact-spelling-variant-readings-receipt.json"),
          ("piedistallo-architectural-recipients.jsonl.gz","piedistallo-architectural-recipients-receipt.json"),
          ("amortir-english-debt-readings.jsonl.gz","amortir-english-debt-readings-receipt.json"),
          ("intercursus-communication-dealings-readings.jsonl.gz","intercursus-communication-dealings-readings-receipt.json"),
          ("reused-exact-pivot-recipient-cohort.jsonl.gz","reused-exact-pivot-recipient-cohort-receipt.json"),
          ("parallel-sign-ag-assign-activar-readings.jsonl.gz","parallel-sign-ag-assign-activar-readings-receipt.json"),
          ("parallel-sal-curr-exact-readings.jsonl.gz","parallel-sal-curr-exact-readings-receipt.json"),
          ("parallel-curr-fac-discursus-perfectus.jsonl.gz","parallel-curr-fac-discursus-perfectus-receipt.json"),
          ("parallel-pon-conjecture-readings.jsonl.gz","parallel-pon-conjecture-readings-receipt.json"),
          ("tendine-anatomical-formation.jsonl.gz","tendine-anatomical-formation-receipt.json"),
          ("pon-spatial-oppose.jsonl.gz","pon-spatial-oppose-receipt.json"),
          ("anglo-norman-falconry-exact-branches.jsonl.gz","anglo-norman-falconry-exact-branches-receipt.json"),
          ("anglo-norman-vesture-exact-neutral-branches.jsonl.gz","anglo-norman-vesture-exact-neutral-branches-receipt.json"),
          ("gaffiot1934-exact-recipient-branches.jsonl.gz","gaffiot1934-exact-recipient-branches-receipt.json"),
          ("medieval-independent-grouped-branch-recoveries.jsonl.gz","medieval-independent-grouped-branch-recoveries-receipt.json"),
          ("owner-exact-model-decisions-20261203-formations.jsonl.gz","owner-exact-model-decisions-20261203-formations-receipt.json"),
          ("spanish-dicca-attested-first-models.jsonl.gz","spanish-dicca-attested-first-models-receipt.json"),
          ("italian-treccani-classical-and-local-exact-models.jsonl.gz","italian-treccani-classical-and-local-exact-models-receipt.json"),
          ("italian-strig-exact-existing-model-scopes.jsonl.gz","italian-strig-exact-existing-model-scopes-receipt.json"),
          ("french-tlfi-full-classical-formation-paths.jsonl.gz","french-tlfi-full-classical-formation-paths-receipt.json"),
          ("french-original-parent-and-serial-models.jsonl.gz","french-original-parent-and-serial-models-receipt.json"),
          ("french-extended-verified-latin-bridges.jsonl.gz","french-extended-verified-latin-bridges-receipt.json"),
          ("verified-shared-classical-model-paths.jsonl.gz","verified-shared-classical-model-paths-receipt.json")):
        historic_raw=gzip.decompress((work/historic_name).read_bytes())
        historic_receipt=json.loads((work/historic_receipt_name).read_text())
        if sha256(historic_raw).hexdigest()!=historic_receipt["output_sha256"]:
            raise ValueError("classical model attestations differ from their source lock")
        for x in map(json.loads,historic_raw.splitlines()):
            i=x["archive_id"];a=archive[i]
            if not same_scope(a,x["family"],x["language"],x["word"],x["lexeme"],x["sense"],a["family"]):
                raise ValueError("classical chain must not cross its exact native or localized reading")
            forms[i].append(dict(lane=historic_name,component=x["first_component"],
                 stable_model=x["stable_model"],source=x["reference"],explanation=x["historical_pivot"]["explanation"] if "historical_pivot" in x else x["decision_reason"]))
    from verify_independent_editorial_formation_delta import bind_into_assembly
    if (work/"stage643-independent-editorial-formation-delta-20261203.json").exists():
        bind_into_assembly(work,archive,development_slots,confirmed,prior_work,owner,forms)
    for nm,(f,w,c,reference,explanation) in EN_CONTROLS.items():
        i="et11:membership:"+nm; a=archive[i]
        if (a["family"],a["language"],a["word"])!=("et11:family:"+f,"en",w):raise ValueError("documentary control drift")
        forms[i].append(dict(lane="control.first_substantive_event",component=c,
             stable_model=f"stage643:model:{f}:en:{c}",source=reference,explanation=explanation))

    serial="documented-serial-morphynet-formations.jsonl.gz"
    serial_raw=gzip.decompress((work/serial).read_bytes())
    serial_lock=json.loads((work/"documented-serial-morphynet-formations-receipt.json").read_text())
    if sha256(serial_raw).hexdigest()!=serial_lock["output_sha256"]:raise ValueError("serial chain locked data changed")
    for x in map(json.loads,serial_raw.splitlines()):
        i=x["archive_id"];a=archive[i];parent=archive[x["source_scope"]]
        if (a["family"],a["language"],a["word"])!=(x["family"],x["language"],x["word"]) or (
                parent["family"],parent["language"],parent["word"])!=(x["family"],x["language"],x["base"]):
            raise ValueError("serial derivative crosses exact language or family")
        if not any(f.get("stable_model")==x["stable_model"] for f in forms[x["source_scope"]]):
            raise ValueError("serial derivation lacks a frozen prior component")
        forms[i].append(dict(lane=serial,component=x["first_component"],
             stable_model=x["stable_model"],source=x["documentary_loci"],
             explanation="Documented later suffix is subordinate to the earlier historical model."))

    for fname,receipt,digest_field in (
         ("documented-independent-native-prefixes.jsonl.gz","documented-serial-morphynet-formations-receipt.json","prefix_sha256"),
         ("documented-historical-negative-prefixes.jsonl.gz","documented-historical-negative-prefixes-receipt.json","sha256")):
        prefix_raw=gzip.decompress((work/fname).read_bytes())
        r=json.loads((work/receipt).read_text())
        if sha256(prefix_raw).hexdigest()!=r[digest_field]:raise ValueError("scope-specific prefix evidence altered")
        for x in map(json.loads,prefix_raw.splitlines()):
            i=x["archive_id"]; ar=archive[i]
            if (ar["family"],ar["language"],ar["word"])!=(x["family"],x["language"],x["word"]):
                raise ValueError("prefix evidence crosses historical root or language")
            if "lexeme" in x and (ar["lexeme"],ar["sense"])!=(x["lexeme"],x["sense"]):
                raise ValueError("prefix evidence does not belong to that lexeme")
            if not x["first_component"].endswith("-"):raise ValueError("non-prefix in independent prefix lane")
            forms[i].append(dict(lane=fname,component=x["first_component"],
                 stable_model=x["stable_model"],source=x.get("native_dictionary",x.get("documentary_loci")),
                 explanation="For a root, a documented independent prefix has precedence in the Stage 4.8 classifier."))

    for x in read_rows(work,"sharoff-ru-pos-scope-observations.jsonl.gz"):
        i="et11:membership:"+x["archive_id"]
        if i not in archive:raise ValueError("unbound original corpus observation")
        a=archive[i]
        if not same_scope(a,x["family"],x["language"],x["word"],x["lexeme_id"],x["sense_id"],a["family"]):
            raise ValueError("pos-only evidence must not cross reading")
        if x["standalone_lexeme_ipm_certified"] or x["sense_ipm_certified"]:
            raise ValueError("pos-only evidence cannot be exact")
        pos_evidence[i].append([x["approved_source_id"],x["source_status"],x["measured_tag_ipm"]])

    # A scoped historical-role correction changes only an experimental
    # canonical key. Existing immutable corpus observations keep their exact
    # word, reading, IPM and recalculated F. Arbitrary conflicts still fail closed.
    key_lane="verified-concedere-classical-prefix-roles"
    # The file and all of its exact scope identities already passed the
    # independent attestation checks above.
    for p in read_rows(work,key_lane+".jsonl.gz"):
        oldkey=p["prior_unsupported_semantic_key_to_reconcile"]
        if oldkey is None:continue
        i=p["archive_id"];new=p["stable_model"];first=p["first_component"]
        if i in owner or not any(a["stable_model"]==oldkey and a["component"]==first for a in forms[i]):
            raise ValueError("targeted lexical model metadata correction lost its exact experimental predecessor")
        if any(a["stable_model"] not in {None,oldkey,new} or a["component"]!=first for a in forms[i]):
            raise ValueError("do not rewrite a conflicting model edge or different component")
        for a in forms[i]:
            if a["stable_model"]==oldkey:
                a["superseded_experimental_prefix_function_key"]=oldkey
                a["stable_model"]=new
        for a in lexical[i]:
            if a["model"]==oldkey:
                a["superseded_experimental_prefix_function_key"]=oldkey
                a["model"]=new
    lane="abstineo-exact-local-allomorph-consolidation"
    pins=json.loads((work/(lane+"-receipt.json")).read_text())
    raw=gzip.decompress((work/(lane+".jsonl.gz")).read_bytes())
    if sha256(raw).hexdigest()!=pins["output_sha256"]:
        raise ValueError("abstineo exact signed lexical roles changed")
    for p in map(json.loads,raw.splitlines()):
        i=p["archive_id"];x=archive[i]
        previous,new=p["previous_model"],p["canonical_model"]
        oldc,newc=p["previous_first_component"],p["canonical_first_component"]
        if i in owner or not same_scope(x,p["family"],p["language"],p["word"],p["lexeme"],p["sense"],x["family"]) or not p["membership_unchanged"] or not p["source_frequency_unchanged"]:
            raise ValueError("cannot reconcile a different authority or lexical scope")
        if not any(a["stable_model"]==previous and a["component"]==oldc for a in forms[i]):
            raise ValueError("superseded Allomorph proof not in the exact original scope")
        if any(a["stable_model"] not in {previous,new,None} or a["component"] not in {oldc,newc} for a in forms[i]):
            raise ValueError("source role conflicts, not a documented narrow alias")
        for a in forms[i]:
            a["superseded_experimental_prefix_function_key"]=previous
            a["retained_original_formative_component"]=oldc
            a["stable_model"]=new
            a["component"]=newc
        for a in lexical[i]:
            if a["model"]==previous:
                a["superseded_experimental_prefix_function_key"]=previous
                a["model"]=new
    owner_rank_excluded={}
    adr="owner-exact-model-decisions-20261203"
    sub=json.loads((work/(adr+"-receipt.json")).read_text())
    locked=gzip.decompress((work/(adr+"-derivative-rank-exclusions.jsonl.gz")).read_bytes())
    if sha256(locked).hexdigest()!=sub["derivative_rank_exclusion_output_sha256"]:
        raise ValueError("owner derivative exclusion proof drift")
    for q in map(json.loads,locked.splitlines()):
        i=q["archive_id"];a=archive[i]
        if (i in owner or i in owner_rank_excluded or not same_scope(a,q["family"],q["language"],q["word"],q["lexeme"],q["sense"],a["family"])
            or q["decision"]!="owner_do_not_count_exact_anatomical_reading_as_derivative"
            or not q["archive_and_sources_preserved"] or q["other_readings_excluded"] or forms[i]):
            raise ValueError("derivative exclusion is not limited to the preserved exact historical archive sense")
        owner_rank_excluded[i]=q
    out=[]; pool_results=[]; catalogue={}; model_groups=defaultdict(list); authority=Counter()
    for i,a in sorted(archive.items()):
        f=owner[i]["family"] if i in owner else a["family"]
        exact=(f,a["language"],a["word"],a["lexeme"],a["sense"])
        if i in owner:
            state="owner_accepted" if owner[i]["decision"].startswith("owner_accepted") else "owner_excluded"
        elif exact in prior_work or a["old_status"]=="owner_scope_retained":state="prior_owner_working_scope"
        elif a["old_status"]=="owner_scope_excluded_or_transferred":state="prior_owner_excluded_or_transferred"
        elif exact in confirmed:state="exact_confirmed_archive_scope"
        else:state="no_working_admissibility_claim"
        authority[state]+=1
        components=sorted({x["component"] for x in forms[i]})
        ids=sorted({x["stable_model"] for x in forms[i] if x["stable_model"]})
        exactF=frequency_hull(lexical[i])
        blockers=[]
        if f is None:blockers.append("no_current_exact_family")
        if state in {"owner_excluded","prior_owner_excluded_or_transferred"}:blockers.append("excluded_or_transferred")
        elif state=="no_working_admissibility_claim":blockers.append("no_confirmed_exact_membership")
        if i in owner_rank_excluded:blockers.append("owner_excluded_this_exact_sense_from_derivative_rank")
        elif a["role"]=="base":blockers.append("base_is_not_a_derivative")
        elif not components:blockers.append("first_significant_component_unresolved")
        elif not ids:blockers.append("documented_component_without_canonical_model_key")
        if len(components)>1 or len(ids)>1:blockers.append("discordant_documentary_interpretations")
        if exactF is None:blockers.append("no_verified_lexeme_frequency_interval")
        if a["role"]!="base" and len(components)==1 and len(ids)==1:
            model_groups[ids[0]].append(i)
        r=dict(a,scope=i,family=f,authority=state,owner=owner.get(i),documented_first_component=components[0] if len(components)==1 else None,
               documented_model=ids[0] if len(ids)==1 and len(components)==1 else None,frequency_F=exactF,
               frequency_is_sense_specific=False,evidence_locators=forms[i],lexical_frequency_lanes=lexical[i],
               pos_observations_without_lexeme_allocation=pos_evidence[i],blockers=blockers,final_representative=None)
        if i in owner_rank_excluded:r["owner_derivative_rank_exclusion"]=owner_rank_excluded[i]
        catalogue[i]=r;out.append(r)
    for g in old:
        data=[catalogue[r["id"]] for r in g["archive_scope_rows"]]
        if any(x["old_model"]!=g["model_id"] for x in data):raise ValueError("lost or reassigned archived scope")
        blockers=set(t for x in data for t in x["blockers"])|{"global_candidate_inventory_not_certified"}
        if not data:blockers.add("no_active_archived_member")
        pool_results.append(dict(old_model=g["model_id"],family=g["family"],language=g["language"],
          all_archived_scopes_retained=[x["scope"] for x in data],
          proven_components=sorted({x["documented_first_component"] for x in data if x["documented_first_component"]}),
          exact_frequency_scopes=[x["scope"] for x in data if x["frequency_F"] is not None],
          blockers=sorted(blockers),model_pool_closed=False,final_representative=None))

    # A classical lexical pivot is an exact historical identity, not an ending
    # label. Its earliest component cannot drift across lexical readings or
    # borrowing languages. Keep evidence untouched and fail closed on conflicts.
    pivot_components=defaultdict(set)
    for record in out:
        key=record["documented_model"]
        if key and ":latin-pivot:" in key:
            namespace,pivot=key.split(":latin-pivot:",1)
            pivot_components[namespace.rsplit(":",1)[0],pivot].add(record["documented_first_component"])
    if any(len(parts)>1 for parts in pivot_components.values()):
        raise ValueError(("documented pivot has divergent first component",{
            k:sorted(v) for k,v in pivot_components.items() if len(v)>1}))

    documented_groups=[]
    for id,scopes in sorted(model_groups.items()):
        records=[catalogue[k] for k in scopes]
        if len({(x["family"],x["language"]) for x in records})!=1:raise ValueError("stable model crosses language/family")
        r=select(id,[dict(scope=q["scope"],lexeme=q["lexeme"],F=q["frequency_F"] or [0,100],model=id,
                       confirmed_membership=q["authority"] in {"owner_accepted","prior_owner_working_scope","exact_confirmed_archive_scope"},
                       first_component_proven=True,excluded=q["authority"] in {"owner_excluded","prior_owner_excluded_or_transferred"},
                       exact_lexeme_frequency=q["frequency_F"] is not None) for q in records],False)
        documented_groups.append(dict(r,model=id,archived_pool_ids=sorted({q["old_model"] for q in records if q["old_model"]})))
    a,b,c,d=(catalogue["et11:membership:"+i] for i in ("1780","1784","4277","4278"))
    if a["documented_model"]==b["documented_model"] or c["documented_model"]!=d["documented_model"]:
        raise ValueError("agent/process or serial suffix regression")
    # Compare topology; ordinary archive labels are never promoted to evidence.
    old_to_new=defaultdict(set); new_to_old=defaultdict(set)
    for x in out:
        if x["documented_model"] and x["old_model"]:
            old_to_new[x["old_model"]].add(x["documented_model"])
            new_to_old[x["documented_model"]].add(x["old_model"])
    old_splits={k:sorted(v) for k,v in sorted(old_to_new.items()) if len(v)>1}
    new_merges={k:sorted(v) for k,v in sorted(new_to_old.items()) if len(v)>1}
    receipt=dict(archives=len(out),archived_model_pools=len(pool_results),
                historical_archive_pools_with_distinct_proven_first_models=old_splits,
                documentary_models_across_multiple_previous_archive_pools=new_merges,
                scopes_with_documented_first_component=sum(bool(x["documented_first_component"]) for x in out),
                scopes_with_exact_lexical_frequency=sum(x["frequency_F"] is not None for x in out),
                scopes_with_conflicting_components=sum("discordant_documentary_interpretations" in x["blockers"] for x in out),
                scope_authority_counts=dict(authority),bound_research_model_groups=len(documented_groups),
                final_representatives=0,production_changed=False,
                reviewed_bindings_sha256=dump(work/"integrated-reviewed-bindings.jsonl.gz",
                    [x for x in out if x["evidence_locators"] or x["owner"]]),
                scope_sha256=dump(work/"integrated-model-scope-evidence.jsonl.gz",out),
                pool_sha256=dump(work/"integrated-archived-model-frontiers.jsonl.gz",pool_results),
                research_sha256=dump(work/"integrated-documented-formation-groups.jsonl.gz",documented_groups))
    (work/"integrated-model-scope-evidence-receipt.json").write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n")
    print(receipt,flush=True)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","base","member"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.base,a.member)
