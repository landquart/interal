"""Distinguish a modern attachment analysis from the exact historical first model."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json,re,unicodedata
from lxml import html
from inventory_model_frequency_scopes import dump
from verify_english_gcide_first_models import load
from reopen_classical_model_chains import digest,E,LS_URL,LS_PIN

CORRECTED={
 "1045":("préventif", "Dér. sav. du lat. praeventum", ("n38169","n38166"),
         "The primary article gives learned formation on the Latin supine; the earlier prae- is shared with prévention without assuming that noun is the parent."),
 "11719":("temporalité","Empr. au lat. chrét. temporalitas",("n47729","n47728"),
          "The modern French surface analysis points to temporel, but the documented Latin donor temporalitas already continues temporalis."),
 "12262":("attributif","supin du lat. attribuere",("n4390",),
          "The exact derivation uses the Latin supine of attribuere, retaining the first ad- independently of attribution."),
 "7038":("mentalité","Empr. à l'angl. mentality",("n28722",),
          "The French word returns via English mentality from French mental; the earliest confirmed -alis on mens is the same independently evidenced formation."),
 "771":("mobilité","Empr. au lat. mobilitas",("n29349","n29348"),
        "The direct Latin mobilitas loan explicitly continues mobilis, preserving the earlier formation rather than treating French mobile as a historical parent."),
 "11887":("intentionnel","Au sens 3, dér. de intention",("n24136",),
          "The primary article separates intentionalis and a learned/current local formation on intention. Neither changes the earlier derived family prefix in- in the documentary root chain."),
}
HOLD={
 "12698":"The TLFi states a probable English borrowing; a modern vocaliser + suffix analysis is not historical proof for this exact branch.",
 "9276":"The exact noun is software portability. A separate English/current technical loan route needs its own evidence; do not inherit the conflated same-form portable analyses.",
 "9296":"The local reportar plus suffix clause does not establish the chronological route versus the recorded English/French reporter corridor.",
}
EXTRA={
 "3223":["https://www.cnrtl.fr/definition/concr%C3%A9tisations","Official TLFi explicitly gives concrétiser plus the later -(a)tion."]
}
PORTABLE={
 "archive_id":"et11:membership:9265","model":"stage643:model:port:fr:native-suffix:capacity:-able",
 "source":"https://www.cnrtl.fr/definition/portable","independent_publisher":"https://www.dictionnaire-academie.fr/article/A9P3452","old_model":"stage643:model:port:fr:latin-pivot:portabilis",
 "selector":"Que l’on peut porter et déplacer facilement.",
 "old_meaning_that_cannot_license_current_branch":"supportable"
}

def text(s):return " ".join(s.split())
def retrieve(w,c):
    a=load(w,"fr-tlfi-priority-documentary-routes.full","output_sha256")
    out={}
    for p in a:
        if p["status"]!="exact_head_and_POS_one_history":continue
        f=c/(sha256(p["url"].encode()).hexdigest()+".html")
        b=f.read_bytes()
        if sha256(b).hexdigest()!=p["article_sha256"]:raise ValueError("primary exact archive renamed or changed")
        xe=html.fromstring(b)
        etym,=[text(q.text_content()) for q in xe.xpath('//*[contains(concat(" ",normalize-space(@class)," ")," s-etymology ")]')
                if q.text_content().strip()]
        h=sha256(etym.encode()).hexdigest()
        if h!=p["history_observation_slots"][0]["text_sha256"]:raise ValueError("historical scope does not reproduce")
        for i,k in p["exact_archive_scopes"]:out[i]=(p["canonical"],h,etym,p["requested_pos"])
    return out
def run(w,cache,ls):
    if digest(ls)!=LS_PIN:raise ValueError("ancient etymon evidence edition changed")
    latin={r[1].decode():sha256(r[0]).hexdigest() for r in E.finditer(ls.read_bytes())}
    archive={q["scope"]:q for q in load(w,"integrated-model-scope-evidence","scope_sha256")}
    frozen=load(w,"french-classical-lane-before-source-role-reconciliation","output_sha256")
    tl=retrieve(w,cache)
    target=archive[PORTABLE["archive_id"]]
    url,h,etym,tag=tl[target["scope"]]
    if (target["word"],target["family"],target["gloss"],tag)!=("portable","et11:family:port",PORTABLE["selector"],"adjectif"):
        raise ValueError("portable branching applies only to this archived French reading")
    if target["documented_model"] not in (PORTABLE["old_model"],PORTABLE["model"]):
        raise ValueError("unverified correction cannot override other model history")
    if not all(p in etym for p in ("Dér. de porter","suff. -able","au sens 2","portabilis","supportable")):
        raise ValueError("meaning-specific TLFi disambiguation has not been reproduced")
    a=[r for r in frozen if r["archive_id"]==target["scope"]]
    if len(a)!=1 or a[0]["stable_model"]!=PORTABLE["old_model"]:raise ValueError("scope before correction is unavailable")
    port=dict(archive_id=target["scope"],family=target["family"],language="fr",word="portable",lexeme=target["lexeme"],sense=target["sense"],
        first_component="-able",stable_model=PORTABLE["model"],reference=[PORTABLE["source"],[url,h],PORTABLE["independent_publisher"]],
        decision_reason="The exact archived carrying sense does not inherit the Latin tolerability branch. The noun/verb source makes historical French derived porter + -able explicit; the modern technical English round trip is retained separately.",
        primary_history_separated_by_current_scope=True,scope_aggregate_will_not_be_reassigned_until_proven=True,production_changed=False)
    out=[port];d=Counter();notes=[]
    for p in load(w,"expanded-morphynet-serial-candidate-witnesses","output_sha256"):
        k=p["archive_id"];i=k.rsplit(":",1)[-1];a=archive[k];base=archive[p["source_scope"]]
        if (a["family"],a["word"])!=(p["family"],p["word"]) or base["documented_model"]!=p["stable_model"] and i!="9276":
            raise ValueError("documentary proposition changed its exact lexical history")
        if i in HOLD:
            notes.append(dict(archive_id=k,word=a["word"],reason=HOLD[i]));d["held_discrepant_or_uncertain_donor"]+=1;continue
        narrative="An exact native attachment clause applies a later suffix to this previously documented first formation."
        src=[q for q in p["documentary_loci"]]
        if i in CORRECTED:
            word,clause,entries,reason=CORRECTED[i];s0,dig,h0,_=tl[k]
            if a["word"]!=word or clause not in h0:raise ValueError("source-specific current wording not found")
            src=[s0,dig,[[j,latin[j],LS_URL] for j in entries]]
            narrative=reason;d["independent_publisher_corrected_intermediate_but_same_first_component"]+=1
        elif i in EXTRA:
            src=EXTRA[i]+src;d["additional_exact_publisher_special_entry"]+=1
        elif a["language"]=="fr":
            r=tl.get(k)
            if not r or not re.search(r"(?:dér[.](?:\s+sav[.])?|dénominatif)\s+d(?:e|u|['’])\s*"+re.escape(base["word"])+r"(?:[1-3])?\s*\*",r[2],re.I):
                notes.append(dict(archive_id=k,word=a["word"],reason="No explicit TLFi primary current parent confirmed in exact article."));d["held_missing_independent_French_primary_clause"]+=1;continue
            src=[r[0],r[1],src];d["direct_French_primary_publisher_confirmed"]+=1
        else:d["confirmed_literal_non_French_native_attachment"]+=1
        out.append(dict(archive_id=k,family=a["family"],language=a["language"],word=a["word"],lexeme=a["lexeme"],sense=a["sense"],
                        first_component=p["first_component"],stable_model=p["stable_model"],reference=src,
                        exact_archive_POS=tl[k][3] if k in tl else ("nom" if i in EXTRA else None),
                        decision_reason=narrative,expected_existing_first_source_scope=p["source_scope"],
                        membership_unchanged=True,model_pool_closed=False,production_changed=False))
    observations=[]
    for a0 in frozen:
        i=a0["archive_id"];r=archive[i];s0,dig,h0,t0=tl[i]
        h0low=h0.casefold()
        has_loan=bool(re.search(r"\b(?:empr[.]|emprunt[ée]|réemprunt)(?=\s|$)",h0low))
        has_alternative=bool(re.search(r"\b(?:peut-être|soit|ou)\b.{0,100}\bempr(?:[.]|unt)",h0low))
        has_derived=bool(re.search(r"\b(?:dér[.]|dérivé|dénominatif)(?=\s|$)",h0low))
        state="meaning_specific_opposite_branch_confirmed" if i==target["scope"] else (
            "review_multiple_lexical_roles_separately" if has_alternative else "no_other_meaning_specific_conflict_proven_in_this_pass")
        if r["word"]=="action":
            state="other_borrowing_hypothesis_applies_to_a_separate_financial_meaning"
        elif r["word"]=="exclamation":
            state="or_in_definition_not_alternative_historical_donor"
        elif r["word"]=="crédibilité":
            state="alternative_later_routes_documented_first_credibilis_branch_preserved"
        observations.append(dict(scope=i,word=r["word"],old_model=a0["stable_model"],historical_source=[s0,dig],
            any_literal_loan_marker=has_loan,any_native_derivational_wording=has_derived,
            explicit_alternative_history_granularity_flag=has_alternative,review_state=state,
            whole_etymology_paragraph_not_used_for_one_meaning_by_default=True,production_changed=False))
    hist_path=w/"french-classical-lane-primary-source-role-census.jsonl.gz"
    prior_state=dict(old_historical_scopes_surveyed=len(observations),
       state_counts=dict(Counter(a["review_state"] for a in observations)),
       updated_other_scopes_without_specific_positive_proof=False,production_changed=False,output_sha256=dump(hist_path,observations))
    (w/"french-classical-lane-primary-source-role-census-receipt.json").write_text(json.dumps(prior_state,indent=2,sort_keys=True)+"\n")
    q=dict(accepted_scope_deltas=len(out),candidate_role_states=dict(d),held_source_roles=notes,
        prior_French_classical_scopes_independently_screened=len(frozen),unmodified_archive_and_original_spelling_frequency=True,
        production_changed=False,output_sha256=dump(w/"independently-reviewed-source-role-model-deltas.jsonl.gz",out))
    (w/"independently-reviewed-source-role-model-deltas-receipt.json").write_text(json.dumps(q,sort_keys=True,indent=2)+"\n")
    print(q,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for a in ("work","cache","lewis"):p.add_argument("--"+a,type=Path,required=True)
    t=p.parse_args();run(t.work,t.cache,t.lewis)
