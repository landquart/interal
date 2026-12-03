"""Rebind exact archived assembly nouns to the same early con- route."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import gzip,json
from itertools import islice
from lxml import html
from audit_remaining_earliest_source_paths import locked
from inventory_model_frequency_scopes import MEMBER_LOCK,digest,dump,sql
from reopen_classical_model_chains import E,H,LS_PIN,LS_URL,latin

ES_PIN="206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1"
CASES={
 "4988":("es","congreso","Junta de varias personas para deliberar sobre algún negocio.",[]),
 "4949":("en","congress","A formal gathering or assembly of persons; a conference held to discuss or decide on a specific question.",[
  ("en-ah.html","ad19cd98e7cddddaa6b21bbf7e498f5939d86ce9cd330299ae37f16203e76329","https://www.ahdictionary.com/word/search.html?q=congress",("A formal assembly of representatives","Latin congressus, meeting","from past participle of congredī"))]),
 "4961":("de","Kongress","конгресс",[
  ("de.html","694a1942d942f730ae049454de5fb4578842e6f1f426c3f30e6a5ddb6e88457e","https://www.duden.de/rechtschreibung/Kongress",("Tagung von Vertretern fachlicher Verbände","lateinisch congressus = Zusammenkunft","zu: congredi","Herkunft englisch Congress"))]),
 "4974":("fr","congrès","Assemblée de plusieurs représentants de différentes puissances, qui se sont rendus dans un même lieu pour y conclure la paix ou pour y délibérer sur les intérêts généraux de divers états.",[
  ("fr.html","b74295ecac1a3eda9bd6e10a55f63bec36ce3d9b72ed823add40e84ec24edeb3","https://www.cnrtl.fr/definition/congr%C3%A8s",("différentes puissances, réunis pour rétablir la paix","ou régler des questions internationales")),
  ("fr-etym.html","916f674b740c4a74fc05f8e345dc5fed0326985a194d3ad1fb02e0ea77e66f7e","https://www.cnrtl.fr/etymologie/congr%C3%A8s",("Empr. au lat.","congressus","action de se rencontrer; entrevue, réunion","l'anglo-amér."))]),
 "5002":("it","congresso","конгресс",[
  ("it.html","d97c00f2179975c2b5c0372530c562c9bdf8e7fc61099626fd1fa40198a41549","https://www.treccani.it/vocabolario/congresso/",("congressus -us «incontro, convegno»","comp. di con- e gradi","Riunione solenne di rappresentanti di più stati"))]),
}
LABEL="congressus-shared-classical-assembly-noun-branches"
def run(w,member,lewis,editors,spanish_native):
    if (digest(member),digest(lewis))!=(MEMBER_LOCK,LS_PIN):
        raise ValueError("pinned original intake changed")
    if digest(spanish_native)!=ES_PIN:
        raise ValueError("pinned original Spanish dictionary edition changed")
    with gzip.open(spanish_native,"rb") as f:
        line=next(islice(f,528853,528854))
    es=json.loads(line)
    if (es["word"],es["lang_code"],es["pos"],es["senses"][0]["glosses"])!=("congreso","es","noun",[CASES["4988"][2]]) or not any("congressus" in v and "congrĕdi" in v for v in es["etymology_texts"]):
        raise ValueError("original Spanish head or exact sense changed")
    spanish_loci=[["https://es.wiktionary.org/wiki/congreso",ES_PIN,528854,sha256(line).hexdigest(),0],["https://dle.rae.es/congreso","DLE 24th edition, noun 1.b"]]
    ls={m[1].decode():m[0] for m in E.finditer(lewis.read_bytes()) if m[1] in {b"n10284",b"n10296",b"n10297"}}
    verb=H.search(ls["n10284"])[1].decode()
    if not verb.startswith("con-") or latin(verb).replace("-","")!="congredior" or b"<etym>gradior</etym>" not in ls["n10284"]:
        raise ValueError("independent Latin source does not establish con- in congredior")
    if b"<mood>Part.</mood>" not in ls["n10296"] or b"<gen>m.</gen> <etym>congredior</etym>" not in ls["n10297"]:
        raise ValueError("Latin nominal and participial head must remain distinct")
    x=locked(w,"integrated-model-scope-evidence.jsonl.gz","integrated-model-scope-evidence-receipt.json","scope_sha256")
    predecessor=locked(w,"stage643-exclusive-outstanding-evidence.jsonl.gz","stage643-exclusive-outstanding-evidence-receipt.json","output_sha256")
    out=[];proved=set()
    with sql(member) as conn:
        for i,(l,word,g,refs) in CASES.items():
            n="et11:membership:"+i;a=x[n]
            data,=conn.execute("SELECT document_json FROM archive_evidence WHERE id=? AND pos='noun' AND archive_status='confirmed'",(i,)).fetchall()
            d=json.loads(data[0]);chain=d["formal_chain"]
            if (a["language"],a["word"],a["gloss"],a["family"],d["sense"])!=(l,word,g,"et11:family:grad",g) or "congressus" not in chain or "congred" not in chain or a["role"]=="base" or a["authority"]!="exact_confirmed_archive_scope" or a.get("owner_derivative_rank_exclusion"):
                raise ValueError("archival scope or exact authority differs")
            m=f"stage643:model:grad:{l}:prefix:together:con"
            if a["documented_model"] not in (None,m): raise ValueError("would conflict with an established model")
            r=[urlpin(file,p,url,parts,editors) for file,p,url,parts in refs]
            if l=="es": r.extend(spanish_loci)
            r.append([LS_URL,[[k,sha256(ls[k]).hexdigest()] for k in ("n10284","n10297")]])
            old,=[o for o in predecessor.values() if o["first_actual_blocker"]=="earliest_model_documentation_needed" and o["scopes_awaiting_current_formative_proof"]==[n]]
            if old["old_model"] in proved: raise ValueError("blocked group recount")
            proved.add(old["old_model"])
            out.append(dict(archive_id=n,language=l,word=word,family=a["family"],lexeme=a["lexeme"],sense=a["sense"],exact_archive_POS="noun",
                first_component="con-:together",stable_model=m,reference=r,
                decision_reason="The exact gathering noun follows nominal Latin congressus in the documentary ancestry of congredior, with con- already present on gradior. This evidence does not migrate any separately categorized legislature, verb, nominal homograph, or inflectional frequency.",
                previous_single_formative_blocker_group=old["old_model"],membership_unchanged=True,frequency_transferred=False,production_changed=False))
    rec=dict(exact_noun_formations=len(out),formerly_single_blocker_groups=len(proved),not_independent_validation_or_final_group_closure=True,production_changed=False,
        output_sha256=dump(w/(LABEL+".jsonl.gz"),out))
    (w/(LABEL+"-receipt.json")).write_text(json.dumps(rec,indent=2,sort_keys=True)+"\n")
    print(rec)
def urlpin(file,p,url,parts,editors):
    h=editors/file
    text=" ".join(html.fromstring(h.read_bytes()).text_content().split())
    if digest(h)!=p or not all(s in text for s in parts): raise ValueError("exact current dictionary scope or pin changed: "+file)
    return [url,p]
if __name__=="__main__":
    p=ArgumentParser()
    for k in ("work","member","lewis","editors","spanish-native"): p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();run(a.work,a.member,a.lewis,a.editors,a.spanish_native)
