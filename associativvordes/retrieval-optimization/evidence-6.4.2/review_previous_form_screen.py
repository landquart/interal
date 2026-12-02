"""Finite adjudications of exact archived reading boundary, preserving prior register status."""
from argparse import ArgumentParser
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
from xml.etree import ElementTree
from zipfile import ZipFile
from intake_stage642 import dump

METHOD_PIN="b782d8a69c2da4e6f763ba15e02a619f2cf11d54b1e22d1265a48e277ed842ea"
TRAH={
 "12170":("fr","extraire","trai","https://www.dictionnaire-academie.fr/article/A9E3578"),
 "12176":("fr","distraire","trai","https://www.dictionnaire-academie.fr/article/A9D2813"),
 "12185":("es","atraer","tra","https://dle.rae.es/atraer"),
 "12187":("es","extraer","tra","https://dle.rae.es/extraer"),
 "12191":("es","retraer","tra","https://dle.rae.es/retraer"),
 "12193":("es","distraer","tra","https://dle.rae.es/distraer"),
 "12202":("it","attrarre","tra","https://www.treccani.it/vocabolario/attrarre/"),
 "12204":("it","estrarre","tra","https://www.treccani.it/vocabolario/estrarre/"),
 "12208":("it","ritrarre","tra","https://www.treccani.it/vocabolario/ritrarre/"),
 "12210":("it","distrarre","tra","https://www.treccani.it/vocabolario/distrarre/"),
}
PASS={
 "8611":("es","pasivo","pas","https://dle.rae.es/pasivo"),
 "8612":("es","pasividad","pas","https://dle.rae.es/pasividad"),
 "8616":("es","pasivamente","pas","https://logeion.org/passivus"),
}
APERI={
 "959":("en","overt"),"961":("en","overture"),"964":("de","Ouvertüre"),
 "967":("fr","ouvrir"),"968":("fr","ouverture"),"969":("fr","ouvert"),
 "970":("fr","réouverture"),"971":("fr","entrouvrir"),"986":("ru","увертюра"),
}
AUD={
 "665":("en","obey","https://lrc.la.utexas.edu/lex/master/0135"),
 "666":("en","oyez","https://lrc.la.utexas.edu/lex/master/0135"),
 "690":("fr","ouïr","https://lrc.la.utexas.edu/lex/master/0135"),
 "701":("es","oír","https://dle.rae.es/o%C3%ADr"),
 "706":("es","oído","https://dle.rae.es/o%C3%ADdo"),
}
EXTRA_POS={
 "3371":("es","seguro","cura","gur",["https://dle.rae.es/seguro"],"The documentary transition securus → seguro retains the root carrier cur/gur; only the initial velar is voiced in the cited Romance branch."),
 "3374":("es","seguridad","cura","gur",["https://dle.rae.es/seguridad","https://dle.rae.es/seguro"],"The exact noun is a derivation of seguro and separately retains the attested gur- carrier in its source-specific sense."),
 "822":("en","scent","senti","scent",["https://www.oxfordlearnersdictionaries.com/us/definition/english/scent_2"],"The archived sense is perception, not inferred from spelling. Earlier sent and the unchanged spoken form survive; written c is a secondary insertion outside the original sound sequence."),
 "10845":("fr","dissoudre","solv","solv",["https://www.dictionnaire-academie.fr/article/A9D2778"],"The cited verb retains the full living present stem dissolv- (nous dissolvons) despite its infinitive. This is the same exact lexeme and ordinary conjugation, not another derivative or an earlier etymon."),
 "10847":("fr","résoudre","solv","solv",["https://www.dictionnaire-academie.fr/article/A9R2080"],"The exact verb has present résolv- (nous résolvons), retaining the documented solv- national correspondence in its current paradigm."),
 "10849":("fr","absoudre","solv","solv",["https://www.dictionnaire-academie.fr/article/A9A0175"],"The legal verb uses present absolv- (nous absolvons). The root is visible in the current paradigm of the same word, not recovered solely through Latin."),
 "10883":("ru","резолюция","solv","золю",[],"The documented resolution/resolutio branch has recognizable Russian золю relative to solu with intervocalic voicing and regular adaptation, not a historically supplied replacement."),
}
CURRENT_PRESENT={"10845":"dissolvons","10847":"résolvons","10849":"absolvons"}

NAIF={
 "7920":("en","naive"),"7921":("en","naivety"),"7922":("en","naivete"),"7923":("en","naif"),
 "7940":("de","naiv"),"7941":("de","Naivität"),"7950":("fr","inné"),"7962":("fr","naïf"),
 "7963":("fr","naïveté"),"8003":("it","naif"),
}
OTHER_NEG={
 "4492":("en","frail","fract","The folk descendant of fragilis loses the g of frag-, unlike the learned fragile; the old root is recovered through the earlier etymon, not a transparent current lexical base."),
 "4512":("fr","frêle","fract","The old French descendant of fragilis loses g and the remaining sequence differs from the learned doublet fragile. The original root is not locatable in modern frêle."),
 "9745":("it","chiedere","quer","The cited family quaerere is historical; the recognizable quer variant is not present in the current chied- stem (the r-bearing part is lost or replaced)."),
 "9750":("it","richiedere","quer","The exact derivative retains chied- of chiedere rather than an identifiable current form of quaer-/quer-; only the earlier stated etymon recovers that component."),
 "11168":("fr","état","sta","The essential initial s of the two-consonant normalized st- is absent from the French carrier of the stated status/stare chain."),
 "11172":("fr","établir","sta","The current établ- lacks initial s of the older lexical carrier establ-, the link to stabilis/stare is historical only."),
 "11173":("fr","établissement","sta","The exact action noun explicitly retains modern établ-, which does not recover the initial s of the old establ-/stabil- carrier."),
 "12889":("en","command","dat","The exact id is command only in the da-family. Even on the stated mandare/dare account, no distinguishable da-/dat- remains in this reading; this does not exclude it from another family such as manu."),
}
STRESS={
 "11229":("en","distress"),"11234":("en","stress"),"11241":("de","Stress"),
 "11247":("fr","détresse"),"11250":("fr","stress"),"11258":("es","estrés"),
 "11265":("it","stress"),"11270":("ru","стресс"),"11271":("ru","стрессовый"),
}
BORDERLINE={
 "11231":("en","constrain","strict","The historically derived strain/strain-like carrier preserves str and a nasal, but the English exact reading lacks an independently validated correspondence to normalized strig- rather than just an old cognate chain."),
 "11232":("en","constraint","strict","The precise French participial route gives a nasal carrier. Its admissibility as a national strig- reflex is not established by either the old wordform or suffix alone."),
 "11233":("en","strain","strict","The attested inherited branch is distinct from stress, but it does not by itself establish the exact national form strai(n)- as a valid counterpart of strig-."),
 "11243":("fr","restreindre","strict","The historical restringere path is established. Whether current streind-/streign- retains enough of the root requires a specific admissibility judgement, not a transfer from learned strict-."),
 "5595":("de","injizieren","ject","The source supports Latin inicere, but the current German alternate jiz- is not the previously attested jekt- carrier. Boundary admissibility remains unverified for this exact reading."),
 "5630":("es","objeción","ject","The original obiectio branch is clear, but no validated equivalence between the exact carrier jec- in this derivative and the normalized jac- or documented ject- is supplied."),
 "7943":("fr","naître","nat","The current present stem naiss- is real and must be considered separately from naïf. Its historic sc to ss correspondence and admissibility need a specific scoped rule, not a decision based only on the infinitive."),
 "911":("en","murrain","mori","The animal-disease meaning and morina etymon are attested, but an admissible living murr- boundary is not established by the dated source alone."),
 "960":("en","pert","aperi","The recorded archaic sense and apheretic source apert are known. Whether loss of initial a leaves a sufficient current pert- counterpart is not resolved by the etymology alone."),
}

NEG_POLICY="Диагностика касается конкретных чтений, не всей строки и не отменяет архивный статус."

def load_rule(method):
    b=method.read_bytes()
    if sha256(b).hexdigest()!=METHOD_PIN:raise ValueError("unexpected methodology")
    with ZipFile(method) as z:
        dw=ElementTree.fromstring(z.read("word/document.xml"))
    p=["".join(t.text or "" for t in a.findall(".//{*}t")) for a in dw.findall(".//{*}p")]
    d=[(i,x) for i,x in enumerate(p) if "Деформированными считаются формы" in x]
    reja=[(i,x) for i,x in enumerate(p) if "Примеры деформированных форм" in x and "reja" in x]
    if len(d)!=1 or len(reja)!=1:raise ValueError("methodology section missing")
    return {"file_sha256":METHOD_PIN,"rule_paragraph":d[0][0]+1,"rule_sha256":sha256(d[0][1].encode()).hexdigest(),
            "explicit_negative_example_paragraph":reja[0][0]+1}

EXTRA_POS.update({
 "11254":("es","constreñir","strict","streñ",["https://stel.ub.edu/diccaxv/dictionary/ViewLema/5884"],"In the cited constringere branch Spanish retains str- and the documented palatalized nasal in streñ-. The dated forms directly support that national assimilation for this verb."),
 "11257":("es","estrechar","strict","strech",["https://stel.ub.edu/diccaxv/dictionary/ViewLema/24429","https://temporalweb.asale.org/diccionario-estudiante/estrechar"],"The specific verb is estrecho + -ar, with estrecho traced to strictum. Prothetic e and the Spanish ct to ch change leave a recognizable assimilated root for this exact branch."),
})
OTHER_NEG.update({
 "871":("es","seso (мозг; рассудок)","senti","The historical sensus link is established but the exact ses- national form has lost the internal nasal of the documented root and does not preserve the accepted sent-/sens- carrier."),
 "11245":("fr","contraindre","strict","The documented constringere path has lost the initial s of the normalized strig- carrier as well as the old final guttural in this exact modern lexeme. This is separate from the still distinct restreindre case."),
 "11249":("fr","contrainte","strict","The exact action/result noun is based on contraindre and does not restore the lost s or the guttural part of the old strig- carrier."),
})

def decision(id_):
    if id_ in TRAH:
        l,w,c,url=TRAH[id_]
        return l,w,"tract","documentary_non_deformation_supported",c,[url],"Documented Latin trahere derivative, with the transparent modern infinitive of the corresponding family. This exact carrier is preserved before its language-specific ending; loss of Latin h does not erase the recognizable root."
    if id_ in PASS:
        l,w,c,url=PASS[id_]
        return l,w,"pass","documentary_non_deformation_supported",c,[url,"https://logeion.org/passivus"],"The historical branch is passivus/passivitas, from pati. Spanish single s does not erase the preserved pas- element; evidence for an adjective, nominal derivative or manner adverb stays scope-specific."
    if id_ in APERI:
        l,w=APERI[id_]
        return l,w,"aperi","non_deformation_refuted_proposed",None,["https://www.dictionnaire-academie.fr/article/A9O1025",
        "https://dictionnaire-academie.fr/article/A9O1007"],"The historical relationship is preserved, but the inherited overt/ouvr/уверт carrier replaces both the initial a and the root p of aper-. Neither remains in these exact modern readings; recovery requires the earlier etymon."
    if id_ in AUD:
        l,w,url=AUD[id_]
        extra=(" The d of oído reflects the participial segment of audītus, not recovery of the original intervocalic root d." if w=="oído" else "")
        return l,w,"audi","non_deformation_refuted_proposed",None,[url],"The historical path to audire is documented but the modern reading's carrier has lost essential material of aud-; the earlier form must be recovered to identify it."+extra
    if id_ in EXTRA_POS:
        l,w,f,c,refs,reason=EXTRA_POS[id_]
        return l,w,f,"documentary_non_deformation_supported",c,refs,reason
    if id_ in NAIF:
        l,w=NAIF[id_]
        source="https://www.dictionnaire-academie.fr/article/A9I1348" if w=="inné" else "https://www.dictionnaire-academie.fr/article/A9N0022"
        return l,w,"nat","non_deformation_refuted_proposed",None,[source],"The exact historical path is recorded. In the naif/naiv and né carrier the defining consonantal part of nat-/nasc- is missing; the old form is needed to reconstruct the root."
    if id_ in OTHER_NEG:
        l,w,f,reason=OTHER_NEG[id_]
        return l,w,f,"non_deformation_refuted_proposed",None,[],reason
    if id_ in STRESS:
        l,w=STRESS[id_]
        return l,w,"strict","non_deformation_refuted_proposed",None,["https://www.dictionnaire-academie.fr/article/A9S3015","https://www.dictionnaire-academie.fr/article/A9D2139"],"The historical stress/destresse branches trace to the tightly bound family, but the exact national stres-/tres- carriers do not retain its identifying final ig/ict material. The explicit local loan or derivative carries the shortened form, not the older national root."
    if id_ in BORDERLINE:
        l,w,f,reason=BORDERLINE[id_]
        return l,w,f,"insufficient_exact_non_deformation_evidence",None,[],reason
    if id_=="3363":
        return "fr","sûr","cura","non_deformation_refuted_proposed",None,[],"The cited seür/securus path is historical, but no distinguishable cur- component remains in sûr: the root consonant c is lost and the initial s is not a reflex of it."
    raise KeyError(id_)

def run(work,method):
    matrix=load_rule(method)
    raw=gzip.decompress((work/"archive-removal-reasons-108.jsonl.gz").read_bytes())
    proof=json.loads((work/"archive-removal-reasons-receipt.json").read_text())
    if sha256(raw).hexdigest()!=proof["output_uncompressed_sha256"]:raise ValueError("source removal ledger changed")
    by={r["stage02"]["id"]:r for r in map(json.loads,raw.splitlines())}
    result=[]
    desired=set(TRAH)|set(PASS)|set(APERI)|set(AUD)|set(EXTRA_POS)|set(NAIF)|set(OTHER_NEG)|set(STRESS)|set(BORDERLINE)|{"3363"}
    with sqlite3.connect((work/"experimental-evidence.sqlite").resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as db:
        for i in sorted(desired,key=int):
            r=by[i];l,w,f,status,stem,urls,reason=decision(i)
            record,=db.execute("SELECT document_json FROM archive_evidence WHERE id=?",(i,)).fetchone()
            a=json.loads(record)
            if (r["language"],r["word"],r["archive_label"])!=(l,w,f) or r["stage11"]["class"]!="provisional_form_screen":
                raise ValueError(f"{i}: source scope changed")
            if a["current_status"]!="confirmed" or not all(a[x] for x in ("sense","formal_chain","sources")):
                raise ValueError(f"{i}: archive attestation absent")
            if stem and stem.casefold() not in CURRENT_PRESENT.get(i,w).casefold():raise ValueError(f"{i}: unsupported carrier")
            result.append({**r,"documentary_result":status,"retained_carrier":stem,"current_paradigm_form_when_needed":CURRENT_PRESENT.get(i),"exact_reading":a["sense"],
                  "source_refs":a["sources"],"formal_chain_sha256":sha256(a["formal_chain"].encode()).hexdigest(),
                  "supplementary_refs":urls,"methodology":matrix,"reason":reason,
                  "requires_release_authorization":True,"production_changed":False})
    # The methodology names reja explicitly, and DLE binds both agricultural
    # readings to one regula article; a separate grille homonym is not covered.
    source_blob=gzip.decompress((work/"native-open-readings-220.jsonl.gz").read_bytes())
    source_receipt=json.loads((work/"native-open-readings-receipt.json").read_text())
    if sha256(source_blob).hexdigest()!=source_receipt["output_uncompressed_sha256"]:raise ValueError("native source mismatch")
    reja,=[r for r in map(json.loads,source_blob.splitlines()) if (r["query"],r["language"],r["word"])==("et11:element:regul","es","reja")]
    article,=[a for a in reja["reading_options"] if a["line"]==886592 and a["pos"]=="noun"]
    tokens=("Instrumento de hierro","Labor o vuelta")
    controls=[]
    for n_,prefix in enumerate(tokens):
        reading=article["senses"][n_]
        if reading["slot"]!=n_ or not any(g.startswith(prefix) for g in reading["glosses"]):raise ValueError("unexpected homograph reading")
        controls.append({"family":"et11:family:regul","language":"es","word":"reja","status":"exact_methodology_exclusion_by_article_slot",
                         "locator":{"archive_sha256":article["archive_sha256"],"line":article["line"],"slot":n_,
                                    "raw_sha256":article["raw_sha256"],"dictionary":"https://dle.rae.es/reja","dictionary_reading":f"reja 1 sense 1.{chr(97+n_)}"},
                         "methodology":matrix,"scope":"Agricultural reading only, not reja 2.",
                         "published_membership_changed":False})
    digest=dump(work/"exact-methodology-exclusion-controls.jsonl.gz",controls)
    n=len(result)
    rep={"status":"finite_archive_boundary_review_stage_open","reviewed":n,"outcomes":dict(Counter(r["documentary_result"] for r in result)),
         "not_checked_from_original_76":76-n,"unresolved_national_boundaries":sum(r["documentary_result"]=="insufficient_exact_non_deformation_evidence" for r in result),"scope_policy":NEG_POLICY,
         "output_uncompressed_sha256":dump(work/"finite-archive-boundary-decisions.jsonl.gz",result),
         "exact_methodology_controls":len(controls),"exact_methodology_controls_sha256":digest,"published_memberships_changed":0,"closed_test_used":False,"production_changed":False}
    (work/"finite-archive-boundary-decisions-receipt.json").write_text(json.dumps(rep,sort_keys=True,indent=2,ensure_ascii=False)+"\n")
    print(rep)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--work",type=Path,required=True)
    p.add_argument("--method",type=Path,required=True)
    a=p.parse_args()
    run(a.work,a.method)
