"""Retain competing French constringere readings without changing normative membership."""
from argparse import ArgumentParser
import csv,json,re
from collections import defaultdict
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
import gzip
from inventory_model_frequency_scopes import BASE_LOCK,MEMBER_LOCK,digest,dump,sql
from reconcile_french_prefix_pool import LEXBOOK,LEX_LOCK
from reopen_classical_model_chains import E,H,LS_PIN,LS_URL
from review_frequency_model_frontier import recalc
from verify_english_gcide_first_models import load

KEY="stage643:model:strig:fr:prefix:together:con"
CASES={
 "contraindre":("11245","VER","verb","https://www.dictionnaire-academie.fr/article/A9C3880","Inherits classical constringere."),
 "contrainte":("11249","NOM","noun","https://www.dictionnaire-academie.fr/article/A9C3882","The lexicalized substantive is distinct from the feminine participle of contraindre."),
 "constricteur":(None,"NOM","noun","https://www.cnrtl.fr/definition/constricteur/adjectif","In the anatomical noun reading the same Latin supine supplies later -eur."),
 "constrictif":(None,"ADJ","adj","https://www.dictionnaire-academie.fr/article/A9_0083","Exact Latin constrictivus derives from constringere."),
 "constrictor":(None,None,"adj","https://www.dictionnaire-academie.fr/article/A9C3773","An independently named scientific Latin loan continues the earlier prefix."),
 "vasoconstricteur":(None,None,"adj","https://www.dictionnaire-academie.fr/article/A9V0228","A later coined compound with constricteur; treat as a candidate route pending ordinary lexical admissibility.")
}
def run(w,base,member,book,repo,lewis,native):
    if (digest(base),digest(member),digest(book),digest(lewis))!=(BASE_LOCK,MEMBER_LOCK,LEX_LOCK,LS_PIN):
        raise ValueError("changed source pins")
    origins=[m[0] for m in E.finditer(lewis.read_bytes()) if m[1]==b"n10651"]
    q,=origins
    if b"con-stringo" not in H.search(q)[1]:raise ValueError("wrong Latin root")
    ancient=[LS_URL,"n10651",sha256(q).hexdigest()]
    ref={a["scope"]:a for a in load(w,"integrated-model-scope-evidence","scope_sha256")}
    lead=ref["et11:membership:11246"]
    if lead["documented_model"]!=KEY:raise ValueError("cannot compare against another same-family model")
    cfg={s["id"]:s for s in json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"]}
    f=repo/"frequency lists"/LEXBOOK
    if digest(f)!=cfg[LEXBOOK]["sha256"]:raise ValueError("book frequency adaptation changed")
    approved={z:Decimal(c) for vals in json.loads(f.read_text(),parse_float=Decimal).values() for z,c in vals.items() if z in CASES}
    raw=defaultdict(list)
    with book.open(encoding="utf8",newline="") as f:
        for i,r in enumerate(csv.DictReader(f,delimiter="\t",quoting=csv.QUOTE_NONE),2):
            if r["lemme"] in CASES and r["islem"]=="1" and r["lemme"]==r["ortho"]:
                raw[r["lemme"]].append([i,r["cgram"],r["freqlemlivres"]])
    if digest(native)!="224fce45865bad43c4f43f11d0f6fc84e044ffda8407c549609639cfc7d38cc7":
        raise ValueError("current independent French morphology edition changed")
    native_loci={}
    flags={"contraindre":("verb","to compel; force"),"contrainte":("noun","constraint")}
    with gzip.open(native,"rb") as stream:
        for row,b in enumerate(stream,1):
            if not any(c.encode() in b for c in flags):continue
            a=json.loads(b);k=a.get("word")
            if a.get("lang_code")!="fr" or k not in flags or a.get("pos")!=flags[k][0]:continue
            useful=[g for s in a.get("senses",()) if s.get("glosses") and not s.get("form_of") and not s.get("alt_of") for g in s["glosses"]]
            if not useful:continue
            if k in native_loci or flags[k][1] not in useful:raise ValueError("current unique same-POS French lexical reading not established")
            native_loci[k]=[row,sha256(b).hexdigest()]
    if row!=404127 or set(native_loci)!=set(flags):raise ValueError("current independent French source incomplete")
    outs=[]
    with sql(base) as d,sql(member) as m:
        for w0,(old,pos,name,url,explanation) in CASES.items():
            i="et11:membership:"+old if old else None
            if i:
                scr=ref[i]
                if scr["authority"]!="no_working_admissibility_claim" or scr["word"]!=w0:raise ValueError("current held status changed")
                r=d.execute("SELECT split,status FROM archival_diagnostic WHERE id=?",(i,)).fetchone()
                if r!=("development","role_unresolved") or m.execute("SELECT 1 FROM owner_boundary_resolution WHERE id=?",(i,)).fetchone():
                    raise ValueError("prior owner verdict or protected partition must be preserved")
            D=defaultdict(set)
            for no,p,v in raw[w0]:D[p].add(Decimal(v))
            accepted_book=None
            if w0 in approved and D and all(len(v)==1 for v in D.values()) and sum(next(iter(v)) for v in D.values())==approved[w0]:
                # This is original grammatical strata only, not a lexical
                # reading bound for a polysemous homograph in this report.
                accepted_book=float(next(iter(D[pos]))) if D[pos] else None
            b=d.execute("SELECT payload FROM spelling_frequency WHERE language='fr' AND word=? AND mode='exact'",(w0,)).fetchone()
            # A missing spelling or list never yields a constructed point.
            base_data=json.loads(b[0])["observations"] if b else []
            os=[dict(source=z["source"],ipm=[0,z["upper_IPM"] if not any(x["match"]!="exact" for x in z["hits"]) else None]) for z in base_data]
            ceiling=recalc(os,cfg)[0][1] if os else 100
            conditional=None
            if i and accepted_book and base_data:
                q=[dict(source=z["source"],ipm=[accepted_book,accepted_book] if z["source"]==LEXBOOK else z["ipm"]) for z in os]
                conditional=recalc(q,cfg)[0]
            out=dict(word=w0,POS=name,model=KEY,language="fr",archival_scope_if_present=i,
                dictionary=url,earliest_classical_prefix="con-",exact_earliest_classical_locus=ancient,
                verified_same_history=explanation,original_book_grammatical_stratum_not_lexical_IPM=accepted_book,
                precise_original_book_loci=raw[w0],archival_comparator_floor=lead["frequency_F"][0],
                full_spelling_envelope_only=[0,ceiling],no_normative_inclusion_awarded=True,
                typed_book_lexical_experiment_F_if_admitted=conditional,
                demonstrably_beats_documented_incumbent_if_admitted=bool(conditional and conditional[0]>lead["frequency_F"][1]),
                not_a_specific_sense_F=True,exact_modern_lexical_POS_locator=native_loci.get(w0),
                formal_non_deformation_of_each_reading_still_under_review=True,archive_IPM_not_overwritten=True,production_changed=False)
            outs.append(out)
    p=dict(observed_documentary_candidates=len(outs),prior_development_only_records_reread=2,
        typed_conditional_challengers=sum(bool(a["demonstrably_beats_documented_incumbent_if_admitted"]) for a in outs),
        protected_records_used_for_tuning=False,complete_candidate_horizon=False,production_changed=False,
        output_sha256=dump(w/"french-strig-con-observed-competitive-horizon.jsonl.gz",outs))
    (w/"french-strig-con-observed-competitive-horizon-receipt.json").write_text(json.dumps(p,sort_keys=True,indent=2)+"\n")
    print(p,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for a in ("work","base","member","book","repo","lewis","native"):p.add_argument("--"+a,type=Path,required=True)
    q=p.parse_args();run(q.work,q.base,q.member,q.book,q.repo,q.lewis,q.native)
