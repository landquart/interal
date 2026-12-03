"""Rebind exact fac noun routes only where the historical manu compound is attested."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json,re
from lxml import html
from audit_remaining_earliest_source_paths import locked
from inventory_model_frequency_scopes import MEMBER_LOCK,digest,dump,sql
from reopen_classical_model_chains import E,H,LS_PIN,LS_URL,latin

LABEL="manufactura-medieval-compound-recipient-branches"
DE=("de.html","ad271fbe0b246a6e481e9660979c66ce9eaf7eb5daf62f8c648d2694c4e62830",
    "https://www.duden.de/rechtschreibung/Manufaktur",("in Handarbeit hergestellt werden","englisch manufacture","mittellateinisch manufactura"))
EN=("en.html","608335958879f5ac03c1a2aebeba937d2178dbd597ef119ca997e2eae21428a5",
    "https://www.ahdictionary.com/word/search.html?q=manufacture",("from Old French","Medieval Latin","Latin factūra"))
FR0=("fr-etym.html","e24007c0e93cfb9a5c2abb65bbd25c964344b1208abf9ca7f4c8b8866740d928",
    "https://www.cnrtl.fr/etymologie/manufacture",("manifactura «construction» (1458","manū facere","de manus «main» et de facere"))
FR1=("fr.html","1b956c9c83b3618efeaf956afbc4e471ff74b34e60fa1c72f4e25a1cb76c9519",
    "https://www.cnrtl.fr/definition/manufacture",("fabrication de certains produits","technique manuelle"))
IT=("it.html","5607d0600a28baadbb06359c7c503a5993cde40c147b5b64cd87bd4a721ae7e7",
    "https://www.treccani.it/vocabolario/manifattura/",("manufactura, der. di manu facĕre","complesso dei lavori","materia prima viene trasformata"))
RU0=("ru-vasmer.html","ddf1bc3897235f061d1b2f36437787623b521f5b148b19f4611b0142156588f6",
    "https://lexicography.online/etymology/vasmer/%D0%BC/%D0%BC%D0%B0%D0%BD%D1%83%D1%84%D0%B0%D0%BA%D1%82%D1%83%D1%80%D0%B0",("Вероятно, через польск. manufaktura","от лат. manufactūra"))
RU1=("ru-mas.html","c7ce1a1d65ad0c09721082a5f792c82e6f14b0300cb8dfdced1b6bc52cbace37",
    "https://lexicography.online/explanatory/mas/%D0%BC/%D0%BC%D0%B0%D0%BD%D1%83%D1%84%D0%B0%D0%BA%D1%82%D1%83%D1%80%D0%B0",("разделением труда при ручной ремесленной технике","Устар. Фабрика"))
DMLBS=("dmlbs.html","89855256c94d627cd14f78e1461226bca789a7e5d1e2dcf8309852383fb41260",
    "https://logeion.org/manufactura",("manufactured article","1617","manifacturas"))
CASES={
    "1215":("de","Manufaktur","noun","eine (historische) Produktionsstätte, in der gewerbliche Waren handwerklich in der Serie hergestellt werden, die Vorstufe zur Fabrik","historical manual-production establishment",[DE,EN]),
    "1253":("fr","manufacture","noun","ручное производство","hand manufacture, not manufactured goods",[FR0,FR1]),
    "1299":("es","manufactura","unknown","мануфактура (истор. предприятие ручного труда)","establishment, DLE 24 noun sense 1.b",[]),
    "1345":("it","manifattura","noun","insieme di operazioni ordinate e dettagliate, di natura prevalentemente manuale e strumentale, che permettono di trasformare materie prime in manufatti e loro componenti","production operations, not the finished object",[IT]),
    "1389":("ru","мануфактура","noun","экон., истор. капиталистическое промышленное предприятие, в котором производство ведётся ручными орудиями при детальном разделении труда с минимальной автоматизацией производственных процессов, либо с полным её отсутствием","historical manual industrial establishment",[RU0,RU1]),
}
def editorial(f,p,url,cues,folder):
    w=folder/f
    a=html.fromstring(w.read_bytes(),parser=html.HTMLParser(encoding="utf-8")).text_content()
    a=re.sub(r"\\u([0-9a-fA-F]{4})",lambda m:chr(int(m[1],16)),a)
    a=" ".join(re.sub("<[^>]+>"," ",a).split()).casefold()
    if digest(w)!=p or not all(c.casefold() in a for c in cues):
        raise ValueError("editorial branch witness changed: "+f)
    return [url,p]
def run(w,member,lewis,editors,spanish_capture):
    if (digest(member),digest(lewis))!=(MEMBER_LOCK,LS_PIN):
        raise ValueError("pinned archive or Latin edition changed")
    rae=" ".join(spanish_capture.read_text().split())
    if not all(s in rae for s in ("Diccionario de la lengua española, 24.ª edición","manufactura","manu factura","1.b. f.","Lugar donde se fabrica una manufactura")):
        raise ValueError("DLE must independently supply establishment sense and noun POS")
    mid=editorial(*DMLBS,editors)
    phrase=editorial(*FR0,editors)
    ids={b"n17516",b"n27977",b"n27978"}
    ls={m[1]:m[0] for m in E.finditer(lewis.read_bytes()) if m[1] in ids}
    if latin(H.search(ls[b"n17516"])[1].decode())!="facio" or latin(H.search(ls[b"n27977"])[1].decode())!="manus" or b"i. q. bonus" not in ls[b"n27978"]:
        raise ValueError("classical lexical hand/verb sources differ")
    cl=[LS_URL,[[k.decode(),sha256(ls[k]).hexdigest()] for k in (b"n17516",b"n27977")]]
    arc=locked(w,"integrated-model-scope-evidence.jsonl.gz","integrated-model-scope-evidence-receipt.json","scope_sha256")
    old=locked(w,"stage643-exclusive-outstanding-evidence.jsonl.gz","stage643-exclusive-outstanding-evidence-receipt.json","output_sha256")
    out=[]; seen=set()
    with sql(member) as conn:
        for i,(l,word,pos,gloss,reading,refs) in CASES.items():
            n="et11:membership:"+i
            a=arc[n]
            data,=conn.execute("SELECT document_json FROM archive_evidence WHERE id=? AND pos=? AND archive_status='confirmed'",(i,pos)).fetchall()
            d=json.loads(data[0]); form=d["formal_chain"]
            if (a["language"],a["word"],a["gloss"],a["family"],d["sense"])!=(l,word,gloss,"et11:family:fac",gloss) or "manufactur" not in form.lower() or a["role"]=="base" or a["authority"]!="exact_confirmed_archive_scope" or a.get("owner_derivative_rank_exclusion"):
                raise ValueError("exact formative scope drift: "+n)
            m=f"stage643:model:fac:{l}:latin-pivot:manufactura"
            if a["documented_model"] not in (None,m): raise ValueError("would displace verified model: "+n)
            r=[editorial(*ref,editors) for ref in refs]
            if l=="es":
                r.append(["https://dle.rae.es/manufactura","24th ed., noun 1.b, place of manufacture; historical origin in the same lemma",digest(spanish_capture)])
            for ref in (phrase,mid,cl):
                if ref not in r:r.append(ref)
            row,=[o for o in old.values() if o["first_actual_blocker"]=="earliest_model_documentation_needed" and o["scopes_awaiting_current_formative_proof"]==[n]]
            if row["old_model"] in seen: raise ValueError("duplicate group transition")
            seen.add(row["old_model"])
            extra=(" Vasmer favors probable Polish transmission; the archive proposes German. No single intermediary is asserted." if l=="ru" else
                   " Exact RAE noun evidence is registered separately; the archive POS field remains unknown." if l=="es" else "")
            out.append(dict(archive_id=n,language=l,word=word,family=a["family"],lexeme=a["lexeme"],sense=a["sense"],original_archive_POS=pos,
                exact_documented_POS="noun",first_component="manu-:lexical_compound",stable_model=m,reference=r,editorial_reading=reading,
                decision_reason="The shared historical manufactura branch continues a lexical hand component in manu facere, instead of a generic abstract prefix. Exact recipient lexical history is distinguished from inflections and later separate uses; the original gloss is not changed."+extra,
                previous_single_formative_blocker_group=row["old_model"],membership_unchanged=True,frequency_transferred=False,production_changed=False))
    rec=dict(exact_noun_formations=len(out),formerly_single_blocker_groups=len(seen),not_independent_validation_or_final_group_closure=True,production_changed=False,
        output_sha256=dump(w/(LABEL+".jsonl.gz"),out))
    (w/(LABEL+"-receipt.json")).write_text(json.dumps(rec,indent=2,sort_keys=True)+"\n")
    print(rec)
if __name__=="__main__":
    p=ArgumentParser()
    for k in ("work","member","lewis","editors","spanish-capture"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();run(a.work,a.member,a.lewis,a.editors,a.spanish_capture)
