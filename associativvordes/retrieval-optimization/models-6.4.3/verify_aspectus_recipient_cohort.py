"""Rebind six exact, previously admitted spec nouns; transfer no frequencies."""
import gzip,json,re
from argparse import ArgumentParser
from hashlib import sha256
from itertools import islice
from pathlib import Path
from lxml import html
from audit_remaining_earliest_source_paths import locked
from inventory_model_frequency_scopes import MEMBER_LOCK,digest,dump,sql
from reopen_classical_model_chains import E,H,LS_PIN,LS_URL,latin

LABEL="aspectus-numbered-noun-recipient-branches"
ES_PIN="206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1"
CASES={
 "10967":("en","aspect","The way something appears when considered from a certain point of view.","viewpoint",[
  ("en.html","17aa416f66f70c8d7d1861c179d22f302a31dd3d7f88ef8e32bf7dd0431975fa","https://www.ahdictionary.com/word/search.html?q=aspect",("viewed by the mind","Latin aspectus","ad- + specere"))]),
 "10983":("de","Aspekt","аспект","viewpoint",[
  ("de.html","79243c77939bb97ab51ddf2abff822ca155b10b535656fd86958ee96082ff19c","https://www.duden.de/rechtschreibung/Aspekt",("Betrachtungsweise","lateinisch aspectus"))]),
 "10998":("fr","aspect","вид, внешность","visible appearance",[
  ("fr.html","00b7a765cae8e4bb49218644159e79fe8c04f388c0598c6fa13eedbdfc42c426","https://www.cnrtl.fr/definition/aspect",("d'une personne, apparence qu'elle offre",)),
  ("fr-etym.html","004766de1b837a0d001d357189fc189f157a8c002b14236fbfefd47d1cae9723","https://www.cnrtl.fr/etymologie/aspect",("Empr. au lat. aspectus","au sens de « regard »"))]),
 "11013":("es","aspecto","аспект","faceted viewpoint",[]),
 "11028":("it","aspetto","вид, панорама","visible vista",[
  ("it.html","21b9816ae12be1627d3fc920c0b2674a50da22116d36ad9d275e1c85b71c8a49","https://www.treccani.it/vocabolario/aspetto1/",("aspectus -us, der. di aspicĕre","si presenta agli occhi","del mare, delle montagne"))]),
 "11041":("ru","аспект","книжн. точка зрения, сторона, с которой рассматривается какое-либо явление, понятие","viewpoint",[]),
}

def doc_text(p):
    t=html.fromstring(p.read_bytes()).text_content()
    t=re.sub(r"\\u([0-9a-fA-F]{4})",lambda m:chr(int(m[1],16)),t)
    return " ".join(re.sub("<[^>]+>"," ",t).split())

def run(w,member,lewis,editors,spanish_native,russian_page):
    if (digest(member),digest(lewis),digest(spanish_native)) != (MEMBER_LOCK,LS_PIN,ES_PIN):
        raise ValueError("pinned archive or dictionary edition changed")
    with gzip.open(spanish_native,"rb") as f: line=next(islice(f,50104,50105))
    es=json.loads(line)
    if (es["word"],es["lang_code"],es["pos"])!=("aspecto","es","noun") or "Punto de vista o faceta" not in es["senses"][1]["glosses"][0] or not any("aspectus" in x and "aspicere" in x for x in es["etymology_texts"]):
        raise ValueError("Spanish original head or exact sense changed")
    es_ref=[["https://es.wiktionary.org/wiki/aspecto",ES_PIN,50105,sha256(line).hexdigest(),1],["https://dle.rae.es/aspecto","DLE 24th ed., noun 2, faceta; Latin aspectus"]]
    ru=" ".join(russian_page.read_text().split())
    if not all(s in ru for s in ("Аспект (точка зрения).","из франц. яз.","Франц. aspect восходит к лат. aspectus")) or "XVIII в." not in ru or "Фонвизина" not in ru:
        raise ValueError("Russian page transcript must be from the separately titled viewpoint entry")
    ru_ref=[["https://www.slovorod.ru/etym-shansky/esrja-mgu/_pdf/red-shanski-01.pdf#page=160",
             "N. M. Shansky, Etymological Dictionary of the Russian Language, Moscow University, vol. 1 fasc. 1, printed p. 159, viewpoint head; French intermediary",digest(russian_page)]]
    ls={m[1].decode():m[0] for m in E.finditer(lewis.read_bytes()) if m[1] in {b"n3958",b"n3959",b"n3986"}}
    verb=H.search(ls["n3986"])[1].decode()
    if not verb.startswith("a-") or latin(verb).replace("-","")!="aspicio" or b">adsp-</orth>" not in ls["n3986"]:
        raise ValueError("Latin ad-/a- segmentation not attested")
    if b"<mood>Part.</mood>" not in ls["n3958"] or b"<gen>m.</gen>" not in ls["n3959"] or b"[aspicio]" not in ls["n3959"] or b"Of shape," not in ls["n3959"]:
        raise ValueError("numbered Latin independent noun and participle are distinct")
    arc=locked(w,"integrated-model-scope-evidence.jsonl.gz","integrated-model-scope-evidence-receipt.json","scope_sha256")
    old=locked(w,"stage643-exclusive-outstanding-evidence.jsonl.gz","stage643-exclusive-outstanding-evidence-receipt.json","output_sha256")
    out=[]; seen=set()
    with sql(member) as conn:
        for i,(l,word,gloss,reading,refs) in CASES.items():
            n="et11:membership:"+i
            a=arc[n]
            data,=conn.execute("SELECT document_json FROM archive_evidence WHERE id=? AND pos='noun' AND archive_status='confirmed'",(i,)).fetchall()
            d=json.loads(data[0]); form=d["formal_chain"]
            if (a["language"],a["word"],a["gloss"],a["family"],d["sense"])!=(l,word,gloss,"et11:family:spec",gloss) or not all(p in form.lower() for p in ("aspectus","aspic")) or a["role"]=="base" or a["authority"]!="exact_confirmed_archive_scope" or a.get("owner_derivative_rank_exclusion"):
                raise ValueError("archive authority or exact reading drift: "+n)
            m=f"stage643:model:spec:{l}:prefix:direction:ad"
            if a["documented_model"] not in (None,m): raise ValueError("would displace verified model: "+n)
            r=[]
            for name,pin,url,cues in refs:
                p=editors/name
                if digest(p)!=pin or not all(c in doc_text(p) for c in cues): raise ValueError("publisher scope or pin drift: "+name)
                r.append([url,pin])
            if l=="es": r.extend(es_ref)
            if l=="ru": r.extend(ru_ref)
            r.append([LS_URL,[[k,sha256(ls[k]).hexdigest()] for k in ("n3959","n3986")]])
            row,=[o for o in old.values() if o["first_actual_blocker"]=="earliest_model_documentation_needed" and o["scopes_awaiting_current_formative_proof"]==[n]]
            if row["old_model"] in seen: raise ValueError("duplicate transition")
            seen.add(row["old_model"])
            extra=" Russian viewpoint borrowing is through French per Shansky." if l=="ru" else ""
            out.append(dict(archive_id=n,language=l,word=word,family=a["family"],lexeme=a["lexeme"],sense=a["sense"],exact_archive_POS="noun",
                first_component="ad-",stable_model=m,reference=r,editorial_reading=reading,numbered_latin_head="aspectus2 (noun n3959)",
                decision_reason="The exact recipient noun traces to Latin nominal aspectus, independently distinguished from its participial homograph; its earliest formative is directional ad- in aspicio, not a local adjective, verb, technical reading, or later suffix."+extra,
                previous_single_formative_blocker_group=row["old_model"],membership_unchanged=True,frequency_transferred=False,production_changed=False))
    rec=dict(exact_noun_formations=len(out),formerly_single_blocker_groups=len(seen),not_independent_validation_or_final_group_closure=True,production_changed=False,
        output_sha256=dump(w/(LABEL+".jsonl.gz"),out))
    (w/(LABEL+"-receipt.json")).write_text(json.dumps(rec,indent=2,sort_keys=True)+"\n")
    print(rec)

if __name__=="__main__":
    p=ArgumentParser()
    for k in ("work","member","lewis","editors","spanish-native","russian-page"): p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args(); run(a.work,a.member,a.lewis,a.editors,a.spanish_native,a.russian_page)
