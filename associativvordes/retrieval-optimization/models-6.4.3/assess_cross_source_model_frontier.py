"""Combine archival and crossed-source model competition without certifying open horizons."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
import gzip,json
from hashlib import sha256
from pathlib import Path
from inventory_model_frequency_scopes import dump
from scan_all_documented_model_neighbors import norm

CLEAR={"locked_negative_kept_out_of_rank","owner_exact_archived_reading_not_a_derivative_contender","base_not_a_contender","proven_other_first_model",
       "ceiling_strictly_below_verified_frequency_floor","reconciled_POS_ceiling_strictly_below_verified_frequency_floor"}
def read(work,file,check):
    b=gzip.decompress((work/file).read_bytes())
    if sha256(b).hexdigest()!=check:raise ValueError("wrong locked frontier evidence")
    return list(map(json.loads,b.splitlines()))
def get(work,name):
    return json.loads((work/name).read_text())
def run(work):
    r=get(work,"model-frequency-frontier-priorities-receipt.json")
    a=read(work,"model-frequency-frontier-priorities.jsonl.gz",r["output_sha256"])
    outside_label="expanded-outside-model-neighbor-spelling-bounds"
    if not (work/(outside_label+"-receipt.json")).exists():outside_label="outside-model-neighbor-spelling-bounds"
    outside_r=get(work,outside_label+"-receipt.json")
    b=read(work,outside_label+".jsonl.gz",outside_r["output_sha256"])
    sh=get(work,"es-documented-competitive-horizons-receipt.json")
    extra=read(work,"es-documented-competitive-horizons.jsonl.gz",sh["output_sha256"])
    literal=get(work,"es-valorar-new-competitor-proof.json")
    outside=defaultdict(lambda:defaultdict(list)); fr_book_caps={}
    fr_cap_name="french-original-book-observed-spelling-caps"
    if (work/(fr_cap_name+"-receipt.json")).exists():
        br=get(work,fr_cap_name+"-receipt.json")
        # A checkpoint taken while a new search is running never transfers
        # older caps silently to new observations.
        if br["linked_candidate_spelling_scope_sha256"]==outside_r["output_sha256"]:
            for cap in read(work,fr_cap_name+".jsonl.gz",br["output_sha256"]):
                k=(cap["model"],cap["word"],cap["POS"])
                if k in fr_book_caps or not cap["no_membership_granted"]:raise ValueError("invalid source cap")
                fr_book_caps[k]=cap
    for row in b:
        w=norm(row["word"])
        cap=fr_book_caps.get((row["model"],row["word"],row["pos"]))
        bound=row["bounded_F"]
        receipt=dict(route=row["saved_routes"],report="spelling ceiling; membership not awarded")
        if cap is not None:
            if (cap["original_spelling_only_upper_F"],cap["current_approved_model_floor"])!=(bound[1],row["model_floor"]) or cap["upper_F_after_book_witness"]>bound[1]:
                raise ValueError("wrong original or locus-specific spelling ceiling")
            bound=[0,cap["upper_F_after_book_witness"]]
            receipt["literal_Lexique383_book_lemma_IPM_upper"]=cap["upper_book_IPM"]
            receipt["literal_book_edition"]=cap["original_source_documentation"]
        outside[row["model"]][w].append(dict(lane="checked_reverse_search",word=row["word"],POS=row["pos"],
            bound=bound,recorded=receipt,proof_scope="spelling_only_not_lexical_identity"))
    key="stage643:model:val:es:latin-pivot:ualor"
    if literal["new_normative_membership_awarded"] or literal["observing_complete_indices"] or literal["word"]!="valorar":
        raise ValueError("outsider diagnostic must not revise eligibility")
    outside[key][norm("valorar")].append(dict(lane="exact_research_lexical_candidate",word="valorar",POS="verb",
            bound=literal["lexeme_F"],recorded=literal["public_dictionary"],
            proof_scope="reviewed_historical_route_and_lexical_frequency_only"))
    fr_index=get(work,"sanitas-fr-outer-horizon-receipt.json")
    fr_scope=get(work,"fr-sanitas-finite-dictionary-triage-receipt.json")
    fr_key="stage643:model:san:fr:latin-pivot:sanitas"
    fr_rows={x["word"]:x for x in read(work,"sanitas-fr-outer-horizon-profiles.jsonl.gz",fr_index["all_candidate_profiles_sha256"])}
    for w in fr_scope["possible_research_competitors"]:
        q=fr_rows[w]
        if q["archive_membership"] or q["new_membership_or_model_promoted"]:
            raise ValueError("new French membership not authorized by this audit")
        outside[fr_key][norm(w)].append(dict(lane="localized_french_complete_source_pass",
             word=w,POS=q["linked_original_citations"][0]["pos"],bound=[0,q["F_upper_research_only"]],
             recorded=q["linked_original_citations"][0]["locus"],
             proof_scope="possible_same_model_after_exact_membership_and_frequency_review"))
    ar=get(work,"localized-auditio-model-horizon-receipt.json")
    a0=read(work,"localized-auditio-model-horizon.jsonl.gz",ar["output_sha256"])
    selected_auditio={
        ("es","audicionar"):("https://www.collinsdictionary.com/es/diccionario/espanol-ingles/audicionar",
            "documented_spanish_verb_pending_precise_donor"),
        ("it","radioaudizione"):("https://www.treccani.it/vocabolario/radioaudizione/",
            "documented_compound_retains_audizione_route_pending_lexical_membership"),
    }
    matched=set()
    for q in a0:
        k=q["language"],q["word"]
        if k not in selected_auditio:continue
        url,state=selected_auditio[k]
        matched.add(k)
        outside[q["model"]][norm(q["word"])].append(dict(lane="localized_auditio_retrieval",word=q["word"],
            POS="verb" if q["language"]=="es" else "noun",bound=[0,q["spelling_upper_F"]],recorded=url,proof_scope=state))
    if matched!=selected_auditio.keys():raise ValueError("localized auditio candidate lane incomplete")
    focus={}
    for row in extra:
        if row.get("word")=="valorar":focus["valorar"]=True
    if not focus:raise ValueError("current finite Spanish re-search missing candidate")
    certified=get(work,"verified-external-competitor-source-bounds-receipt.json")
    ceilings={(x["model"],norm(x["word"])):x for x in
              read(work,"verified-external-competitor-source-bounds.jsonl.gz",certified["output_sha256"])}
    french=get(work,"verified-french-sanitas-outside-bounds-receipt.json")
    for x in read(work,"verified-french-sanitas-outside-bounds.jsonl.gz",french["output_sha256"]):
        k=x["model"],norm(x["word"])
        if k in ceilings or x["complete_model_inventory"]:raise ValueError("invalid duplicate contender or complete-pool claim")
        ceilings[k]=x
    rare={
      "sanitarisation":("https://doi.org/10.1684/sss.2018.0118","ordinary_author_attestation_of_sanitarisation_precise_ancestry_open"),
      "sanitariste":("https://stm.cairn.info/revue-sciences-sociales-et-sante-2007-1-page-5","author_documented_neologism_donor_vs_native_formation_pending"),
    }
    for w,(source,state) in rare.items():
        if w not in french["other_original_wordforms_needing_independent_history"]:raise ValueError("unobserved continuation")
        outside[fr_key][norm(w)].append(dict(lane="fr_native_surface_plus_primary_publication",word=w,POS=None,
            bound=[0,100],recorded=source,proof_scope=state))
    novel=get(work,"verified-french-sanitas-novel-outside-bounds-receipt.json")
    for x in read(work,"verified-french-sanitas-novel-outside-bounds.jsonl.gz",novel["output_sha256"]):
        key=x["model"],norm(x["word"])
        if key in ceilings or x["complete_model_inventory"] or not x["donor_unverified"]:
            raise ValueError("invalid novel bound or illicit donor adjudication")
        ceilings[key]=x
    it_file="italian-costrittivo-bounded-competitor-receipt.json"
    if (work/it_file).is_file():
        it=get(work,it_file)
        tk=it["model"]
        if (it["word"],tk)!=("costrittivo","stage643:model:strig:it:prefix:together:con") or not it["target_family_membership_not_awarded"] or it["whole_model_pool_closed"]:
            raise ValueError("named Italian outside scope conflicts with historic formation")
        outside[tk][norm(it["word"])].append(dict(lane="Italian_Treccani_and_original_three_corpus_routes",word=it["word"],POS="adj",
             bound=[0,100],recorded=it["dictionary"],proof_scope="independent_donor_with_complete_frozen_spelling_preimages"))
        host=next((r for r in a if r["model"]==tk),None)
        if not host or not it["F"][1]<host["verified_positive_F_floor"]:
            raise ValueError("strict bound does not compare against tracked competing model")
        ceilings[(tk,norm(it["word"]))]={"incumbent_floor":host["verified_positive_F_floor"],"F":it["F"]}
    different_models={}
    model_file="italian-ricostringere-other-model-boundary-receipt.json"
    if (work/model_file).is_file():
        e=get(work,model_file)
        if e["word"]!="ricostringere" or e["assigned_normative_membership"] or not e["verified_separate_prefix_governs_independent_current_verb"] or e["root_original_model"]==e["verified_other_first_model"]:
            raise ValueError("unproved comparative independent Italian prefix")
        dkey=(e["root_original_model"],norm(e["word"]))
        different_models[dkey]=e["verified_other_first_model"]
        outside[dkey[0]][dkey[1]].append(dict(lane="verified_separate_first_component",word=e["word"],POS="verb",
            bound=[0,100],recorded=e["current_publisher_article"],proof_scope="same_family_possible_but_other_model"))
    ru_loci=get(work,"russian-two-outside-model-frontiers-receipt.json")
    ru_surface=defaultdict(list)
    ru_by={(x["model"],x["word"]):x for x in read(work,"russian-two-outside-model-frontiers.jsonl.gz",ru_loci["output_sha256"])}
    paronym_entry="https://gramota.ru/poisk?mode=all&query=%D0%B8%D0%BD%D1%84%D0%BE%D1%80%D0%BC%D0%B0%D1%86%D0%B8%D0%B5%D0%B9"
    ru_form="stage643:model:form:ru:prefix:direction:in"
    gramota_verified={(ru_form,x) for x in ("информативный","информационный")}
    if not gramota_verified<=ru_by.keys():raise ValueError("independent named Russian candidates missing")
    for (model,w),z in ru_by.items():
        if z["new_normative_membership"] or z["model_pool_closed"] or z["exact_lexical_identity_certified"]:
            raise ValueError("raw Russian outsider did not enact authoritative decisions")
        if z["normalized_family_archived"]:continue
        typed=z["recorded"]
        if not typed and (model,w) not in gramota_verified:
            if z["can_overtake_without_more_source_evidence"]:ru_surface[model].append(w)
            continue
        outside[model][norm(w)].append(dict(word=w,POS="adj" if (model,w) in gramota_verified else typed[0]["pos"],
            lane="named_russian_documentary_route_spelling_upper",
            bound=z["bounded_F"],
            recorded=paronym_entry if (model,w) in gramota_verified else typed,
            proof_scope="deliberately_overinclusive_source_spelling_envelope_not_membership"))
    morph_name="italian-outside-clitic-forms-not-models"
    form_only={}
    if (work/(morph_name+"-receipt.json")).exists():
        mr=get(work,morph_name+"-receipt.json")
        if mr.get("linked_outside_spelling_scope_sha256")==outside_r["output_sha256"]:
            for p in read(work,morph_name+".jsonl.gz",mr["output_sha256"]):
                k=(p["model"],p["word"],p["POS"])
                if (k in form_only or not p["incoming_verb_candidate_is_a_grammatical_form_not_a_lexical_derivative"]
                    or not p["other_POS_reading_not_excluded"] or not p["no_frequency_reassigned"]):
                    raise ValueError("grammatical-only result not scoped to a verbal alternative")
                form_only[k]=p
    con_name="french-strig-con-observed-competitive-horizon"
    if (work/(con_name+"-receipt.json")).exists():
        c=get(work,con_name+"-receipt.json")
        if c["complete_candidate_horizon"] or c["protected_records_used_for_tuning"]:
            raise ValueError("unapproved changes in the competing French constringere horizon")
        for a0 in read(work,con_name+".jsonl.gz",c["output_sha256"]):
            if not a0["no_normative_inclusion_awarded"] or not a0["archive_IPM_not_overwritten"]:
                raise ValueError("external candidate may not silently become a member")
            outside[a0["model"]][norm(a0["word"])].append(dict(word=a0["word"],POS=a0["POS"],
                lane="named_French_constringere_historical_research_competitor",
                bound=a0["full_spelling_envelope_only"],
                recorded={"primary_dictionary":a0["dictionary"],"formal_eligibility_still_open":True,
                          "typed_frequency_interval_if_admitted":a0["typed_book_lexical_experiment_F_if_admitted"]},
                proof_scope="documented_historical_connection_not_normative_membership"))
    historical="spanish-audientia-historic-competitor"
    if (work/(historical+"-receipt.json")).exists():
        cert=get(work,historical+"-receipt.json")
        for z in read(work,historical+".jsonl.gz",cert["output_sha256"]):
            if (not z["modern_ordinary_admissibility_not_certified"] or not z["archival_membership_not_added"]
                or cert["search_exhaustive"]):
                raise ValueError("historically recorded head is not an admitted modern representative")
            outside[z["model"]][norm(z["word"])].append(dict(word=z["word"],POS=z["POS"],
                bound=z["spelling_bound_only"],lane="historical_publisher_same_branch_modern_role_unknown",
                recorded=z["record_sources"],proof_scope=z["status"]))
    owner_exclusions={}
    ex="owner-exact-model-decisions-20261203"
    if (work/(ex+"-receipt.json")).exists():
        o=get(work,ex+"-receipt.json")
        for r in read(work,ex+"-exclusions.jsonl.gz",o["exclusion_output_sha256"]):
            typed=(r["model"],r["word"],r["POS"])
            if (typed in owner_exclusions or r["decision"]!="excluded_as_non_admissible_historical_form_only_in_strig_family"
                or not r["inherited_etymological_connection_not_denied"] or r["excluded_other_word_classes"] or not r["historical_raw_frequency_evidence_retained"]):
                raise ValueError("owner exclusion is not limited to the named exact model and lexical role")
            owner_exclusions[typed]=r
    documented_outside_prefix={}
    pf="french-observed-independent-prefix-excludes-wrong-model"
    if (work/(pf+"-receipt.json")).exists():
        original=get(work,pf+"-receipt.json")
        if original["linked_outside_spelling_scope_sha256"]==outside_r["output_sha256"]:
            for rp in read(work,pf+".jsonl.gz",original["output_sha256"]):
                trip=(rp["competing_model"],rp["word"],rp["POS"])
                if trip in documented_outside_prefix or not all(rp[k] for k in (
                    "new_working_model_not_assigned","different_first_role_proven_for_this_documentary_exact_native_POS",
                    "no_membership_or_F_granted","conserve_other_POS_or_homographs")):
                    raise ValueError("source reviewer evidence not limited to exact observed spelling and POS")
                documented_outside_prefix[trip]=rp
    # Unlike prefix-role exclusions, these disambiguate a homographic parent.
    # An unreviewed alternate native locus or a second typed lane remains open.
    commercial_roles={}
    homographs="french-facture-outside-exact-commercial-homographs"
    if (work/(homographs+"-receipt.json")).exists() and outside_label.startswith("expanded-"):
        hrec=get(work,homographs+"-receipt.json")
        gre=get(work,"expanded-documentary-model-search-receipt.json")
        graph={(q["model"],q["word"],q["pos"]):q for q in read(work,"expanded-documentary-model-search.jsonl.gz",gre["output_sha256"])}
        for e in read(work,homographs+".jsonl.gz",hrec["output_sha256"]):
            if not (e["no_membership_or_frequency_granted"] and hrec["not_a_census_or_final_closure"]):
                raise ValueError("homograph proof would change membership or final ranking")
            if e["retained_historical_creation_homograph"] or not e["exclude_only_observed_exact_native_POS_from_this_model"]:
                continue
            trip=e["model"],e["word"],e["POS"]
            q=graph.get(trip)
            if q is None or q.get("source_pin") not in (None,e["native_pin"]):
                continue
            current={(z["pinned_line"],z["raw_sha256"],tuple(z["available_ordinary_reading_slots"]),tuple(z["normalized_parent"]))
                     for z in q.get("transitive_documentary_loci",[])}
            only={(e["pinned_line"],e["native_line_sha256"],tuple(e["exact_slots"]),tuple(e["expected_normalized_parent"]))}
            direct={(z[0],z[1],tuple(z[2])) for z in q.get("exact_dictionary_loci",[])}
            if current==only and direct<={(e["pinned_line"],e["native_line_sha256"],tuple(e["exact_slots"]))}:
                if trip in commercial_roles:raise ValueError("duplicate exact homograph proof")
                commercial_roles[trip]=e
    corroborated_positive_outside={}
    secure_name="stage643-french-securus-outside-exact-book-wiki-positive-guards"
    if (work/(secure_name+"-receipt.json")).exists():
        cert=get(work,secure_name+"-receipt.json")
        if not cert["no_normative_membership_changes"] or not cert["no_global_representative_certificate"]:
            raise ValueError("outside corpus evidence must not authorize model closure or membership")
        for q in read(work,secure_name+".jsonl.gz",cert["output_sha256"]):
            trip=(q["model"],q["scope_word"],q["scope_POS"])
            if trip in corroborated_positive_outside or not(q["membership_not_added"] and q["global_pool_not_approved"]):
                raise ValueError("unbound or duplicative outside lexical frequency floor")
            corroborated_positive_outside[trip]=q
    positive_outside_consumed=set()
    prefix_records_consumed=set()
    commercial_records_consumed=set()
    excluded_consumed=set()
    output=[];n=Counter()
    for row in a:
        k=row["model"];floor=row["verified_positive_F_floor"]; known=row["frontier_candidates_by_reason"]
        leaders=known.get("may_be_frequency_leader_in_observed_subpool",[])
        archive_unknown={x:y for x,y in known.items() if x not in CLEAR and x!="may_be_frequency_leader_in_observed_subpool" and y}
        prior=floor>0 and len(leaders)==1 and not archive_unknown
        other=[]
        for w,options in sorted(outside[k].items()):
            # If there are multiple documentary roles, avoid constraining the unbound
            # ones with one lexeme. The most permissive recorded bound wins.
            for q in options:
                c=form_only.get((k,q["word"],q["POS"]))
                if c is not None:
                    q["grammatical_only_as_this_exact_verbal_reading"]=[c["exact_base_verb"],c["pronoun"],c["independent_grammar"]]
                o=owner_exclusions.get((k,q["word"],q["POS"]))
                if o is not None:
                    q["no_normative_competition_in_this_exact_owner_excluded_lexical_role"]=True
                    excluded_consumed.add((k,q["word"],q["POS"]))
                h=documented_outside_prefix.get((k,q["word"],q["POS"]))
                if h is not None:
                    q["different_independent_prefix_model_in_this_exact_role"]=h["independently_named_outside_prefix"]
                    prefix_records_consumed.add((k,q["word"],q["POS"]))
                bill=commercial_roles.get((k,q["word"],q["POS"]))
                if bill is not None and q["lane"]=="checked_reverse_search":
                    q["different_attested_homographic_parent_in_this_exact_route"]=bill["commercial_head"]
                    commercial_records_consumed.add((k,q["word"],q["POS"]))
            lexical_options=[q for q in options if not any(mark in q for mark in (
                "grammatical_only_as_this_exact_verbal_reading","no_normative_competition_in_this_exact_owner_excluded_lexical_role",
                "different_independent_prefix_model_in_this_exact_role","different_attested_homographic_parent_in_this_exact_route"))]
            hi=max(q["bound"][1] for q in (lexical_options or options))
            checked=ceilings.get((k,w))
            if checked:
                if checked["incumbent_floor"]!=floor or checked["F"][1]>=floor or checked["F"][1]>hi:
                    raise ValueError("named source ceiling must be a tighter strict bound for the exact same scope")
            active=checked["F"][1] if checked else hi
            different=different_models.get((k,w))
            documentary=[]
            for option in lexical_options:
                trip=(k,option["word"],option["POS"])
                z=corroborated_positive_outside.get(trip)
                if z is None or trip in positive_outside_consumed:continue
                l0,u0=z["candidate_experimental_F"]
                if z["incumbent_F_range"][0]!=floor or not 0<l0<=u0 or l0>hi:
                    raise ValueError("outside original positive floor conflicts with a scoped earlier observation")
                positive_outside_consumed.add(trip)
                documentary.append(dict(exact_word=trip[1],POS=trip[2],original_source_F_lower=l0,
                    higher_than_current_incumbent_lower=l0>floor,
                    still_requires_normative_admission_and_complete_pool=True))
            other.append(dict(key=w,observations=options,highest_observed_ceiling=hi,
                              documented_separate_model=different,
                              exact_source_consolidated_F=checked["F"] if checked else None,
                              every_observed_reading_is_grammatical_only=all("grammatical_only_as_this_exact_verbal_reading" in q for q in options),
                              every_observed_reading_is_grammatical_or_owner_excluded=all(
                                  "grammatical_only_as_this_exact_verbal_reading" in q or
                                  "no_normative_competition_in_this_exact_owner_excluded_lexical_role" in q for q in options),
                              every_observed_reading_is_excluded_from_this_model_only=not lexical_options,
                              can_overtake_current_floor=bool(lexical_options) and active>=floor and different is None))
            if documentary:
                other[-1]["documented_positive_outside_lexical_F_evidence"]=documentary
        unseen=any(x["can_overtake_current_floor"] for x in other)
        state=("archive_unique_outside_spelling_leads_need_lexical_triage" if prior and ru_surface[k] else
               "archive_unique_no_outside_evidence_global_inventory_open" if prior and not other else
               "archive_unique_external_competitor_open" if prior and unseen else
               "archive_unique_finite_outside_clear_global_inventory_open" if prior else
               "multiple_or_unbound_candidates_in_archive")
        n[state]+=1
        output.append(dict(model=k,language=row["language"],family=row["family"],observed_archive_leaders=leaders,
                   archive_pending=archive_unknown,observed_outside_candidates=other,verified_floor=floor,
                   untriaged_potentially_competitive_outside_spellings=sorted(set(ru_surface[k])),
                   working_ranking_status=state,global_candidate_inventory_closed=False,final_representative=None))
    if len(positive_outside_consumed)!=len(corroborated_positive_outside):
        raise ValueError("an independently typed outside positive proof no longer binds to its exact scope")
    r=dict(models_screened=len(output),state_counts=dict(n),globally_picked_representatives=0,
        exact_positive_outside_lexical_floors_consumed=len(positive_outside_consumed),
        original_french_book_literal_caps_consumed=len(fr_book_caps),
        italian_external_verb_form_only_routes_consumed=len(form_only),
        exact_outside_prefix_roles_excluded_from_wrong_working_model=len(prefix_records_consumed),
        exact_outside_homographic_parent_routes_excluded=len(commercial_records_consumed),
        exact_owner_exclusions_on_candidate_model_readings_consumed=len(excluded_consumed),
        original_french_book_newly_noncompetitive_spelling_scope_routes=sum(bool(x["strictly_clear_observed_scope"]) for x in fr_book_caps.values()),
        production_changed=False,audit_scope="known archival + captured reverse + explicitly adjudicated outside candidates only",
        output_sha256=dump(work/"cross-source-model-frontier-ranking.jsonl.gz",output))
    (work/"cross-source-model-frontier-ranking-receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__);p.add_argument("--work",type=Path,required=True)
    run(p.parse_args().work)
