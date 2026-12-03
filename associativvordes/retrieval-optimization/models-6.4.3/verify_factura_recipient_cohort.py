"""Rebind exact factura noun ancestries while preserving the separate French bill."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from itertools import islice
import gzip,json
from audit_remaining_earliest_source_paths import locked
from inventory_model_frequency_scopes import MEMBER_LOCK,digest,dump,sql
from reopen_classical_model_chains import E,H,LS_PIN,LS_URL,latin
from verify_manufactura_recipient_cohort import editorial

LABEL="factura-distinct-early-nominal-recipient-branches"
ES_PIN="206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1"
IT=("it.html","1525215262cf241dedbb0a7b9c461f18ed412ce0eecdeb49cd19ff68c9dfed3b",
    "https://www.treccani.it/vocabolario/fattura/",("factūra, der. di facĕre","lavoro occorrente per la realizzazione","La nota delle spese o del compenso"))
FR0=("fr-creation.html","b22ad58cddf99ffc3facf8c1acccb367531e57d35ebddcd07b4f6a2075e24204",
    "https://www.dictionnaire-academie.fr/article/A9F0064",("Emprunté du latin factura","Manière dont est composée ou exécutée"))
FR1=("fr-bill.html","12b79a1dc1c8eb72f4f18674699c7696302f3fbc3fb65d1de6a80ef9afeb6eec",
    "https://www.dictionnaire-academie.fr/article/A9F0065",("Dérivé du radical de facteur","agent commercial","Mémoire établi par le vendeur"))
DE=("de.html","eb08fabfb5690e6cc3295717ee92becea8007615b5f9369e001d5c9c96b8bd1b",
    "https://www.duden.de/rechtschreibung/Faktur",("Rechnung für eine gelieferte Ware","italienisch fattura","lateinisch factura"))
CASES={
"1214":("de","Faktur","invoice","invoice through Italian fattura",[DE,IT]),
"1251":("fr","facture","фактура произведения, способ изготовления","manner of making artwork, not a bill",[FR0,FR1]),
"1297":("es","factura","Acción y efecto de hacer.","making or its result",[]),
"1344":("it","fattura","изготовление, счёт","making and bill under the same editorial ancestry, not their statistical merger",[IT]),
}

def run(w,member,lewis,editors,spanish_native):
    if (digest(member),digest(lewis),digest(spanish_native)) != (MEMBER_LOCK,LS_PIN,ES_PIN):
        raise ValueError("pinned edition changed")
    with gzip.open(spanish_native,"rb") as f: line=next(islice(f,66261,66262))
    es=json.loads(line)
    if (es["word"],es["pos"],es["lang_code"],es["senses"][0]["glosses"])!=("factura","noun","es",[CASES["1297"][2]]) or not any("Del latín factura" in s and "facere" in s for s in es["etymology_texts"]):
        raise ValueError("Spanish native locator no longer anchors making")
    es_ref=[["https://es.wiktionary.org/wiki/factura",ES_PIN,66262,sha256(line).hexdigest(),0],["https://dle.rae.es/factura","DLE noun lexical historical anchor, Latin factura; distinct readings not counted here"]]
    ids={b"n17516",b"n17531",b"n17533",b"n17534"}
    ls={m[1]:m[0] for m in E.finditer(lewis.read_bytes()) if m[1] in ids}
    expected={b"n17516":"facio",b"n17531":"factor",b"n17533":"factum",b"n17534":"factura"}
    if {k:latin(H.search(v)[1].decode()) for k,v in ls.items()}!=expected or b"<etym>facio</etym>" not in ls[b"n17534"] or b"<gen>f.</gen>" not in ls[b"n17534"]:
        raise ValueError("Latin making noun and separate factum/factor must not be collapsed")
    cl=[LS_URL,[[k.decode(),sha256(ls[k]).hexdigest()] for k in (b"n17516",b"n17534")]]
    arc=locked(w,"integrated-model-scope-evidence.jsonl.gz","integrated-model-scope-evidence-receipt.json","scope_sha256")
    old=locked(w,"stage643-exclusive-outstanding-evidence.jsonl.gz","stage643-exclusive-outstanding-evidence-receipt.json","output_sha256")
    out=[]; seen=set()
    with sql(member) as conn:
        for i,(l,word,gloss,reading,refs) in CASES.items():
            n="et11:membership:"+i
            a=arc[n]
            data,=conn.execute("SELECT document_json FROM archive_evidence WHERE id=? AND pos='noun' AND archive_status='confirmed'",(i,)).fetchall()
            d=json.loads(data[0]); form=d["formal_chain"]
            if (a["language"],a["word"],a["gloss"],a["family"],d["sense"])!=(l,word,gloss,"et11:family:fac",gloss) or "factura" not in form.lower().replace("ū","u") or a["role"]=="base" or a["authority"]!="exact_confirmed_archive_scope" or a.get("owner_derivative_rank_exclusion"):
                raise ValueError("exact formative scope drift: "+n)
            m=f"stage643:model:fac:{l}:latin-pivot:factura"
            if a["documented_model"] not in (None,m): raise ValueError("would displace verified model: "+n)
            r=[editorial(*ref,editors) for ref in refs]
            if l=="es": r.extend(es_ref)
            r.append(cl)
            row,=[o for o in old.values() if o["first_actual_blocker"]=="earliest_model_documentation_needed" and o["scopes_awaiting_current_formative_proof"]==[n]]
            if row["old_model"] in seen: raise ValueError("duplicate group transition")
            seen.add(row["old_model"])
            extra=(" The French invoice is a different head, expressly analyzed via facteur in its commercial sense; no frequency flows either way." if l=="fr" else "")
            out.append(dict(archive_id=n,language=l,word=word,family=a["family"],lexeme=a["lexeme"],sense=a["sense"],exact_archive_POS="noun",
                first_component="-tura",stable_model=m,reference=r,editorial_reading=reading,numbered_latin_head="factura n17534",
                decision_reason="The exact lexical route reaches the Latin action noun factura derived from facio. Keep this formative separate from factum nominalization, factor, and the earlier manu compound; local head-level proof allocates no corpus count."+extra,
                french_invoice_excluded_from_this_exact_evidence=(l=="fr"),previous_single_formative_blocker_group=row["old_model"],
                membership_unchanged=True,frequency_transferred=False,production_changed=False))
    rec=dict(exact_noun_formations=len(out),formerly_single_blocker_groups=len(seen),not_independent_validation_or_final_group_closure=True,production_changed=False,
        output_sha256=dump(w/(LABEL+".jsonl.gz"),out))
    (w/(LABEL+"-receipt.json")).write_text(json.dumps(rec,indent=2,sort_keys=True)+"\n")
    print(rec)
if __name__=="__main__":
    p=ArgumentParser()
    for k in ("work","member","lewis","editors","spanish-native"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();run(a.work,a.member,a.lewis,a.editors,a.spanish_native)
