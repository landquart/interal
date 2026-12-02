"""Reconcile the 45 open readings into a separate evidence layer for stage 6.4.2."""
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path
from intake_stage642 import dump

HERE=Path(__file__).parent
ACCEPTED_READINGS={
 "12951","12955","12965","12979","13005","13006","13007","13008","13038","13042","13045",
 "13050","13051","13052","13053","13054","13067","13069","13100","13102","13107","13120",
 "13135","13153","13159","13209","13210","13218","13219","13220","13221","13227","13228",
 "13232","13237","13239",
}
SUPPLEMENT={
 "12951":["https://temporalweb.asale.org/diccionario-estudiante/puritano",
          "https://www.cilengua.es/sites/cilengua.es/files/page/docs/glosario_voces_llegadas_del_imperio_britanico_siglo_xix_recaredo_agullo.pdf#page=467"],
 "12965":["https://dle.rae.es/travestismo","https://www.dictionnaire-academie.fr/article/A9T2045"],
 "12979":["https://www.treccani.it/vocabolario/travestitismo/"],
 "13209":["https://www.academie-medecine.fr/le-dictionnaire/index.php?q=adr%C3%A9nergique"],
}
CHECKED={
 "1245":("confirmed","fiz","frequency_hold","lexical_head","Duden attests the exact meaning and Latin purificare. Forcellini analyses purificare as purus + facio; the archived confirmed German fac-family forms rektifizieren and verifizieren corroborate this correspondence without giving a frequency.",
         ["https://www.duden.de/rechtschreibung/purifizieren","https://librinostri.catholica.cz/download/3-4a_Forcellini-PR-RY-text.pdf#page=196"]),
 "12936":("confirmed","vest","frequency_hold","variant_of_lexical_head","Duden has the exact masculine Transvestismus and redirects the reading to Transvestitismus; the historical vest segment remains. BfArM corroborates usage; do not make a separate model.",
          ["https://www.duden.de/rechtschreibung/Transvestismus","https://www.duden.de/rechtschreibung/Transvestitismus","https://klassifikationen.bfarm.de/icd-10-gm/kode-suche/htmlgm2010/block-f60-f69.htm"]),
 "12998":("confirmed","pan","frequency_hold","lexical_head","Dietz uses exact German Panini with singular article and predicate, naming a sandwich. Treccani for panino supplies derivation from pane. This attestation is not a frequency measurement.",
          ["https://www.baecker-dietz.de/catering/","https://www.treccani.it/vocabolario/panino/"]),
 "13103":("confirmed","karn","frequency_hold","lexical_head","Duden separately enters the exact masculine zoological noun Karnivore; its source and Duden karnivor explain the retained karn from Latin carn-; no transfer to the feminine botanical homograph.",
          ["https://www.duden.de/rechtschreibung/Karnivore_Tier","https://www.duden.de/rechtschreibung/karnivor"]),
 "12962":("insufficient_evidence",None,"do_not_recount","variant_or_inflection","Maintain exact adjectival scope as a surface form; the source establishes the verb travestir but not a separate lexical head for this spelling and reading.",
          ["https://dle.rae.es/travestir"]),
 "12963":("insufficient_evidence",None,"do_not_recount","variant_or_inflection","Keep the variant record, not another independently proved lexical head; RAE's documented headword is travestismo. Do not equate this with rejection of the related stem.",
          ["https://dle.rae.es/travestismo"]),
 "13043":("insufficient_evidence",None,"do_not_recount","participle","RAE distinguishes the participle of empanizar from the headword meaning a Bolivian sweet. No evidence to promote the archived adjective to a separate head or model.",
          ["https://dle.rae.es/empanizado","https://dle.rae.es/empanizar"]),
 "13037":("insufficient_evidence",None,"unassessed","composite_reading","The RAE masculine/feminine person and feminine establishment are not the machine noun. The exact owner condition remains unmet; this does not exclude the person reading.",
          ["https://temporalweb.asale.org/diccionario-estudiante/panificador"]),
 "13161":("insufficient_evidence",None,"unassessed","reading_not_yet_bound","Owner approval is preserved. The historical gallicism entry is adjectival or about people. The apparent zoological singular in Panchenko is in apposition to genitive plural хищников, so it is not an unambiguous singular noun in the target meaning.",
          ["https://gufo.me/dict/gallicisms/карнивор","https://hij.ru/read/15082/","https://epizodsspace.airbase.ru/bibl/him-i-jizn/2018/7/46-51.pdf#page=4","https://www.dictionnaire-academie.fr/article/A9C0869"]),
}


def build(root=HERE):
    raw=gzip.decompress((root/"prior-authority-and-review-654.jsonl.gz").read_bytes())
    pin=json.loads((root/"partition-receipt.json").read_text())["sha256"]
    if sha256(raw).hexdigest()!=pin:raise ValueError("review snapshot pin changed")
    batch=list(map(json.loads,raw.splitlines()))
    open_rows=[r for r in batch if not r["priority"].startswith("carry_")]
    if len(open_rows)!=45 or (ACCEPTED_READINGS & set(CHECKED)):raise ValueError("target cohort mismatch")
    if {r["id"].split(":")[-1] for r in open_rows}!=ACCEPTED_READINGS|set(CHECKED):raise ValueError("decision coverage mismatch")
    decisions=[]
    for r in open_rows:
        n=r["id"].split(":")[-1];d=r["documentary_review"] or {}; a=r["archive_route"] or {}
        if n in ACCEPTED_READINGS:
            if (r["priority"]!="documentary_review_ready"
                or d["classification"]!="documentary_supported_exact_spelling_ipm"
                or not all(d.get(k) for k in ("supported_correspondence","finding","sources","positive_exact_spelling_ipm"))):
                raise ValueError(f"{n}: a positive decision lacks the scoped source review")
            status,bound,fq,role,note,links=("confirmed",d["supported_correspondence"],"known_spelling_ipm_only",
                  "lexical_head",d["finding"],d["sources"]+SUPPLEMENT.get(n,[]))
        else:
            status,bound,fq,role,note,links=CHECKED[n]
        if status=="confirmed" and not bound: raise ValueError(n)
        family=r["family"] or a.get("family")
        if not family or (a and family!=a["family"]):raise ValueError("family binding mismatch")
        decisions.append({**{k:r[k] for k in ("id","language","word","lexeme_id","sense_id","pos")},
           "family":family,"evidence_status":status,"correspondence":bound,"frequency_state":fq,"reading_role":role,
           "etymology_and_form_review":note,"sources":list(dict.fromkeys(links)),
           "archival_family_was_unassigned":r["family"] is None,"archive_evidence":r["archive_route"],
           "prior_documentary_review":r["documentary_review"],"owner_annotation":r["new_exact_owner_annotation"],
           "published_membership_changed":False,"model_or_representative_changed":False,"sense_ipm_inferred":False})
    ids=[(r["family"],r["language"],r["lexeme_id"],r["sense_id"]) for r in decisions]
    if len(set(ids))!=len(ids):raise ValueError("ambiguous scoped decisions")
    if sum(bool(r["owner_annotation"]) for r in decisions)!=2:raise ValueError("owner annotation was lost")
    data=dump(root/"first-batch-evidence-45.jsonl.gz",decisions)
    rec={"status":"first_batch_documentary_review_complete_stage_open",
         "decision_counts":dict(Counter(r["evidence_status"] for r in decisions)),
         "frequency_states":dict(Counter(r["frequency_state"] for r in decisions)),
         "carried_prior_decisions":609,"scope_size":654,"documentary_rows_reviewed":len(decisions),
         "published_memberships_changed":0,"production_changed":False,
         "input_sha256":pin,"output_uncompressed_sha256":data}
    (root/"first-batch-evidence-receipt.json").write_text(json.dumps(rec,sort_keys=True,ensure_ascii=False,indent=2)+"\n")
    return rec


if __name__=="__main__":
    print(json.dumps(build(),ensure_ascii=False,sort_keys=True))
