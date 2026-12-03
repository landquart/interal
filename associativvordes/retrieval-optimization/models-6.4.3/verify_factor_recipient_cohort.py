"""Attest exact factor nouns without conflating the agent and action nouns."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from itertools import islice
import gzip,json
from audit_remaining_earliest_source_paths import locked
from inventory_model_frequency_scopes import MEMBER_LOCK,digest,dump,sql
from reopen_classical_model_chains import E,H,LS_PIN,LS_URL,latin
from verify_manufactura_recipient_cohort import editorial

LABEL="factor-classical-agent-noun-recipient-branches"
ES_PIN="206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1"
LAT=("la-gaffiot.html","6e8b027154ab49f2c551b66dae36885b0b710f3aef9e7d1fa093f995f49fe0e6",
 "https://digital-gaffiot.sourceforge.net/F.html#factor",("#factor#factŏr, ōris, m. (facio), faiseur",))
CASES={
 "1213":("de","Faktor","фактор, деятельная причина",[
  ("de.html","43b144a1f15755e27fd080e38888128ff6990788907978bc7658e469714c435f","https://www.duden.de/rechtschreibung/Faktor",("Auswirkungen hat; Umstand","lateinisch factor = Macher"))]),
 "1250":("fr","facteur","фактор, изготовитель",[
  ("fr.html","d6fb229b7de835faf32e0f1722ec241103d74d14d6b5ec3e5f9c2be51652a577","https://www.cnrtl.fr/etymologie/facteur",("Empr. au lat. class. factor","Fabricant d'instruments de musique","des éléments qui concourent à un résultat"))]),
 "1296":("es","factor","Pieza o elemento condicionante que contribuye a lograr un resultado.",[]),
}

def run(w,member,lewis,editors,spanish_native):
    if (digest(member),digest(lewis),digest(spanish_native)) != (MEMBER_LOCK,LS_PIN,ES_PIN):
        raise ValueError("pinned edition changed")
    g=editorial(*LAT,editors)
    with gzip.open(spanish_native,"rb") as f: line=next(islice(f,108626,108627))
    es=json.loads(line)
    if (es["word"],es["pos"],es["lang_code"],es["senses"][0]["glosses"])!=("factor","noun","es",[CASES["1296"][2]]) or not any("Del latín factor" in x for x in es["etymology_texts"]):
        raise ValueError("Spanish exact native locator drift")
    es_ref=[["https://es.wiktionary.org/wiki/factor",ES_PIN,108627,sha256(line).hexdigest(),0],["https://dle.rae.es/factor","DLE 24 noun sense 1, contributing cause; Latin factor, -ōris"]]
    ids={b"n17516",b"n17531",b"n17533",b"n17534"}
    ls={m[1]:m[0] for m in E.finditer(lewis.read_bytes()) if m[1] in ids}
    expected={b"n17516":"facio",b"n17531":"factor",b"n17533":"factum",b"n17534":"factura"}
    if {k:latin(H.search(v)[1].decode()) for k,v in ls.items()}!=expected or b"a maker" not in ls[b"n17531"]:
        raise ValueError("Latin agent noun is not an action noun")
    cl=[LS_URL,[[k.decode(),sha256(ls[k]).hexdigest()] for k in (b"n17516",b"n17531")]]
    arc=locked(w,"integrated-model-scope-evidence.jsonl.gz","integrated-model-scope-evidence-receipt.json","scope_sha256")
    old=locked(w,"stage643-exclusive-outstanding-evidence.jsonl.gz","stage643-exclusive-outstanding-evidence-receipt.json","output_sha256")
    out=[]; seen=set()
    with sql(member) as conn:
        for i,(l,word,gloss,refs) in CASES.items():
            n="et11:membership:"+i
            a=arc[n]
            data,=conn.execute("SELECT document_json FROM archive_evidence WHERE id=? AND pos='noun' AND archive_status='confirmed'",(i,)).fetchall()
            d=json.loads(data[0]); form=d["formal_chain"]
            if (a["language"],a["word"],a["gloss"],a["family"],d["sense"])!=(l,word,gloss,"et11:family:fac",gloss) or "factor" not in form.lower() or a["role"]=="base" or a["authority"]!="exact_confirmed_archive_scope" or a.get("owner_derivative_rank_exclusion"):
                raise ValueError("exact formative scope drift: "+n)
            m=f"stage643:model:fac:{l}:latin-pivot:factor"
            if a["documented_model"] not in (None,m): raise ValueError("would displace verified model: "+n)
            refs=[editorial(*ref,editors) for ref in refs]
            if l=="es": refs.extend(es_ref)
            if l=="fr": refs.append(["https://www.dictionnaire-academie.fr/article/A9F0048","9th edition, noun I.1 maker and II.5 contributing element, both within factor head"])
            row,=[o for o in old.values() if o["first_actual_blocker"]=="earliest_model_documentation_needed" and o["scopes_awaiting_current_formative_proof"]==[n]]
            if row["old_model"] in seen: raise ValueError("duplicate group transition")
            seen.add(row["old_model"])
            extra=" Both maker and contributing element are documented under the single French etymological head; no sense-specific counts may be taken from this proof." if l=="fr" else ""
            out.append(dict(archive_id=n,language=l,word=word,family=a["family"],lexeme=a["lexeme"],sense=a["sense"],exact_archive_POS="noun",
                first_component="-tor",stable_model=m,reference=[*refs,g,cl],numbered_latin_head="factor n17531",
                decision_reason="The exact scope is a recipient of Latin agent noun factor. Gaffiot explicitly identifies facio; do not treat Lewis & Short's id. as a literal facio citation. This -tor branch is distinct from factura, factum, and manu compounds."+extra,
                previous_single_formative_blocker_group=row["old_model"],membership_unchanged=True,frequency_transferred=False,production_changed=False))
    rec=dict(exact_noun_formations=len(out),formerly_single_blocker_groups=len(seen),not_independent_validation_or_final_group_closure=True,production_changed=False,
        not_adjudicated_it_fattore_exact_self_operating_farmer="Treccani management branch does not independently establish own production",
        output_sha256=dump(w/(LABEL+".jsonl.gz"),out))
    (w/(LABEL+"-receipt.json")).write_text(json.dumps(rec,indent=2,sort_keys=True)+"\n")
    print(rec)
if __name__=="__main__":
    p=ArgumentParser()
    for k in ("work","member","lewis","editors","spanish-native"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();run(a.work,a.member,a.lewis,a.editors,a.spanish_native)
