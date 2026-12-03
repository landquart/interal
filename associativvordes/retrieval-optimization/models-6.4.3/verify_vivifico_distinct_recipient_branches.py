"""Attest the documented life compound, not the opposite mortifico lane."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import gzip,json,tarfile
from itertools import islice
from audit_english_gcide_historical_cues import ARCH,ENT,ETY,POS,URL,text
from audit_remaining_earliest_source_paths import locked
from inventory_model_frequency_scopes import MEMBER_LOCK,digest,dump,sql
from reopen_classical_model_chains import E,H,LS_PIN,LS_URL,latin
from verify_manufactura_recipient_cohort import editorial

LABEL="vivifico-life-compound-recipient-branches"
CASES={
 "1175":("en","vivification","noun","The giving of life; vitalization; animation.",[
  ("en.html","6f10bb7ce54bf7b0455142f8f9851395899f7a782f43ff3dadc32ed7c76cf09c","https://webstersdictionary1828.com/Dictionary/vivification",("The act of giving life; revival",))]),
 "1310":("es","vivificar","verb","Dotar de vida, avivar algo",[]),
 "1356":("it","vivificare","verb","to vivify, animate",[
  ("it.html","70b1fb4bb26fcfbc4c80802106df30794216eb76204bafd15bdbf8605cd6a8ea","https://www.treccani.it/vocabolario/vivificare/",("comp. di vivus","Dotare di vita","Rendere più vitale e vigoroso"))]),
}
LAT=("la.html","4bb544665a833b003deeb24d4b725b396cd2ba560907ae3fd74273f3e0237662",
 "https://logeion.org/vivifico",("vivus, facio","vivifier"))
LN=("la-noun.html","0fd1e2c2165e36b891d50dd8413b5b94348a053dfbf513fe408b8b6b8a81ff5a",
 "https://logeion.org/vivificatio",("vīvĭfĭcātĭo, ōnis, f. [vivifico]","a making alive"))
ES_PIN="206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1"

def run(w,member,lewis,editors,gcide,spanish_native):
    if (digest(member),digest(lewis),digest(gcide),digest(spanish_native))!=(MEMBER_LOCK,LS_PIN,ARCH,ES_PIN):
        raise ValueError("pinned edition changed")
    g=[editorial(*c,editors) for c in (LAT,LN)]
    with gzip.open(spanish_native,"rb") as f: line=next(islice(f,85290,85291))
    es=json.loads(line)
    if (es["word"],es["pos"],es["lang_code"],es["senses"][0]["glosses"])!=("vivificar","verb","es",[CASES["1310"][3]]) or not any("Del latín vivificāre" in z for z in es["etymology_texts"]):
        raise ValueError("Spanish exact life-verb locator drift")
    es_ref=[["https://es.wiktionary.org/wiki/vivificar",ES_PIN,85291,sha256(line).hexdigest(),0],["https://dle.rae.es/vivificar","DLE 24 transitive 1 Dar vida, Late Latin vivificāre"]]

    name,offset,pin="gcide-0.54/CIDE.V",834801,"1422658574ed8caa95e7d70ee5147cf86b25288db2d646a27d3e5d5e054e28aa"
    with tarfile.open(gcide,"r:xz") as tree: raw=tree.extractfile(name).read()
    first=ENT.match(raw,offset); nxt=ENT.search(raw,first.end()) if first else None
    data=raw[offset:nxt.start()] if nxt else b""
    if sha256(data).hexdigest()!=pin or text(first[1])!="Vivification" or text(POS.search(data)[1])!="n." or not text(ETY.search(data)[1]).startswith("[L. vivificatio") or "The act of vivifying" not in text(data):
        raise ValueError("English original noun or documentary reading drift")
    en_ref=[URL,name,offset,pin]
    ids={b"n51239",b"n51230",b"n51233",b"n51234"}
    ls={m[1]:m[0] for m in E.finditer(lewis.read_bytes()) if m[1] in ids}
    expected={b"n51239":"uiuus",b"n51230":"uiuificatio",b"n51233":"uiuifico",b"n51234":"uiuificus"}
    if {k:latin(H.search(v)[1].decode()) for k,v in ls.items()}!=expected or b"<etym>vivifico</etym>" not in ls[b"n51230"] or b"<etym>vivus-facio</etym>" not in ls[b"n51234"]:
        raise ValueError("Latin nominal and lexical compound evidence no longer distinguishes the life branch")
    cl=[LS_URL,[[k.decode(),sha256(ls[k]).hexdigest()] for k in sorted(ids)]]
    arc=locked(w,"integrated-model-scope-evidence.jsonl.gz","integrated-model-scope-evidence-receipt.json","scope_sha256")
    old=locked(w,"stage643-exclusive-outstanding-evidence.jsonl.gz","stage643-exclusive-outstanding-evidence-receipt.json","output_sha256")
    out=[]; seen=set()
    with sql(member) as conn:
        for i,(l,word,pos,gloss,refs) in CASES.items():
            n="et11:membership:"+i
            a=arc[n]
            data,=conn.execute("SELECT document_json FROM archive_evidence WHERE id=? AND pos=? AND archive_status='confirmed'",(i,pos)).fetchall()
            d=json.loads(data[0]); form=d["formal_chain"]
            if (a["language"],a["word"],a["gloss"],a["family"],d["sense"])!=(l,word,gloss,"et11:family:fac",gloss) or "vivific" not in form.lower().replace("ī","i").replace("ā","a") or a["role"]=="base" or a["authority"]!="exact_confirmed_archive_scope" or a.get("owner_derivative_rank_exclusion"):
                raise ValueError("exact formative scope drift: "+n)
            m=f"stage643:model:fac:{l}:latin-pivot:vivifico"
            if a["documented_model"] not in (None,m): raise ValueError("would displace verified model: "+n)
            rr=[editorial(*ref,editors) for ref in refs]
            if l=="en": rr.append(en_ref)
            if l=="es": rr.extend(es_ref)
            row,=[o for o in old.values() if o["first_actual_blocker"]=="earliest_model_documentation_needed" and o["scopes_awaiting_current_formative_proof"]==[n]]
            if row["old_model"] in seen: raise ValueError("duplicate group transition")
            seen.add(row["old_model"])
            out.append(dict(archive_id=n,language=l,word=word,family=a["family"],lexeme=a["lexeme"],sense=a["sense"],exact_archive_POS=pos,
                first_component="vivi-:lexical_compound",stable_model=m,reference=[*rr,*g,cl],
                decision_reason="The exact scope reaches the historico-lexical life compound in Late Latin vivifico. Independent editors agree on vivus + facio while exposing or eliding the adjective vivificus. The separate mortifico death compound is not a donor.",
                previous_single_formative_blocker_group=row["old_model"],membership_unchanged=True,frequency_transferred=False,production_changed=False))
    rec=dict(exact_recipient_formations=len(out),formerly_single_blocker_groups=len(seen),not_independent_validation_or_final_group_closure=True,production_changed=False,
        excludes_mortifico_as_donor=True,output_sha256=dump(w/(LABEL+".jsonl.gz"),out))
    (w/(LABEL+"-receipt.json")).write_text(json.dumps(rec,indent=2,sort_keys=True)+"\n")
    print(rec)
if __name__=="__main__":
    p=ArgumentParser()
    for k in ("work","member","lewis","editors","gcide","spanish-native"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();run(a.work,a.member,a.lewis,a.editors,a.gcide,a.spanish_native)
