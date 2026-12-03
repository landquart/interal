"""Attest the first Latin one-mind compound in noun and adjective descendants."""
from argparse import ArgumentParser
import gzip
from hashlib import sha256
from itertools import islice
import json
from pathlib import Path
import tarfile
from audit_english_gcide_historical_cues import ARCH,ENT,ETY,POS,URL,text
from audit_remaining_earliest_source_paths import locked
from inventory_model_frequency_scopes import MEMBER_LOCK,digest,dump,sql
from reopen_classical_model_chains import E,LS_PIN,LS_URL
from verify_manufactura_recipient_cohort import editorial

LABEL="unanimus-one-mind-compound-recipients"
ES_PIN="206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1"
CASES={
 "1783":("en","unanimous","adj","Sharing the same views or opinions, and being in harmony or accord.",None),
 "1833":("it","unanime","adj","Unanime.",("it-adj.html","190f8f07071ffabb79020b1237caa751d163dff2e0dc2a7fab6c0f50202a4005",
    "https://www.treccani.it/vocabolario/unanime/",("lat. class. unanĭmus","comp. di unus","manifestano concordemente la stessa opinione"))),

 "1787":("en","unanimity","noun","The condition of agreement by all parties, the state of being unanimous.",None),
 "1805":("fr","unanime","adj","единодушный",("fr-adj.html","12de13f55648704ec6861d93cb3bdbbae57d8c93885e2e05aa68ee9106c3179a",
    "https://www.cnrtl.fr/etymologie/unanime",("Empr. au lat. unanimus","de unus","et animus"))),
 "1810":("fr","unanimité","noun","Conformité de sentiments, accord complet de suffrages entre plusieurs personnes.",("fr.html",
    "7b2ab3432cdebc9672e77438e042ac469bfc6ff72e88ddf8b852c9dfb7388637","https://www.cnrtl.fr/etymologie/unanimit%C3%A9",
    ("Empr. au lat. unanimitas","dér. de unanimus","conformité d'opinion"))),
 "1818":("es","unánime","adj","единодушный",("es-adj.html","ff8c0befdbb9e364e434d78ddbcd85bb29e51fa9e2827650d42bb98cf2fd79e1",
    "https://lalengua.es/d/academia-1884/un%C3%A1nime",("Del lat unanimis","animus, ánimo"))),
 "1824":("es","unanimidad","noun","Característica propia de lo que es unánime.",None),
 "1839":("it","unanimità","noun","Unanimité.",("it.html","fa855f27f318139d41a1cd50c2cc049b86d087339686e62d759235f7cfd1bf8b",
    "https://www.treccani.it/vocabolario/unanimita/",("dal lat. unanimĭtas","piena concordanza di opinioni"))),
}
ES={1818:(554940,"a26c713c38c13d438dca806753f6001153b1f3f388276e30940e98cca4b3dd3a","unánime","adj","Del latín unanĭmis"),
    1824:(30784,"ad668c88a0f18b7d7b00af5f442beb44c12a3ab4014792c9db8a05e9d19d17bc","unanimidad","noun","Del latín unanimitas")}

def run(w,member,lewis,editors,spanish_native,gcide):
    if (digest(member),digest(lewis),digest(spanish_native),digest(gcide))!=(MEMBER_LOCK,LS_PIN,ES_PIN,ARCH):
        raise ValueError("fixed archive or dictionary changed")
    els={}
    for i,(locus,pin,word,pos,cue) in ES.items():
        with gzip.open(spanish_native,"rb") as f:line=next(islice(f,locus-1,locus))
        a=json.loads(line)
        if (sha256(line).hexdigest(),a["word"],a["pos"],a["lang_code"])!=(pin,word,pos,"es") or not a["etymology_texts"][0].startswith(cue):
            raise ValueError("Spanish exact lexical reading changed")
        els[str(i)]=["https://es.wiktionary.org/wiki/"+word,ES_PIN,locus,pin]
    tar_name,offset,p="gcide-0.54/CIDE.U",272837,"a00a751cd8789f6d1602f3b0ec3bacf69062dcfa9a948f0f6ef6f8bf514bfb8f"
    with tarfile.open(gcide,"r:xz") as t:raw=t.extractfile(tar_name).read()
    first=ENT.match(raw,offset); end=ENT.search(raw,first.end()) if first else None
    d=raw[offset:end.start()] if end else b""
    if (sha256(d).hexdigest()!=p or text(first[1])!="Unanimity" or text(POS.search(d)[1])!="n."
        or "L. unanimitas" not in text(ETY.search(d)[1]) or "state of being unanimous" not in text(d)):
        raise ValueError("English lexical agreement noun changed")
    adj_offset,adj_pin=273084,"35df11cf0660edd70b8c4b1043e34232d079b5a0c024b5f5889268393e6ce889"
    first=ENT.match(raw,adj_offset); end=ENT.search(raw,first.end()) if first else None
    d=raw[adj_offset:end.start()] if end else b""
    if (sha256(d).hexdigest()!=adj_pin or text(first[1])!="Unanimous" or text(POS.search(d)[1])!="a."
        or "unus one + animus mind" not in text(ETY.search(d)[1]) or "Being of one mind" not in text(d)):
        raise ValueError("English lexical agreement adjective changed")
    cl={m[1]:m[0] for m in E.finditer(lewis.read_bytes()) if m[1] in (b"n49730",b"n49731",b"n49733")}
    if b"<etym>unanimus</etym>" not in cl[b"n49731"] or b"<etym>unus-animus</etym>" not in cl[b"n49733"] or b"of one mind" not in cl[b"n49730"]:
        raise ValueError("original lexical compound and abstract noun cross-reference changed")
    latinref=[LS_URL,[[k.decode(),sha256(cl[k]).hexdigest()] for k in sorted(cl)]]
    arc=locked(w,"integrated-model-scope-evidence.jsonl.gz","integrated-model-scope-evidence-receipt.json","scope_sha256")
    old=locked(w,"stage643-exclusive-outstanding-evidence.jsonl.gz","stage643-exclusive-outstanding-evidence-receipt.json","output_sha256")
    out=[]; seen={}
    with sql(member) as conn:
        for i,(l,word,pos,gloss,src) in CASES.items():
            n="et11:membership:"+i
            a=arc[n]
            data,=conn.execute("SELECT document_json FROM archive_evidence WHERE id=? AND pos=? AND archive_status='confirmed'",(i,pos)).fetchall()
            d=json.loads(data[0])
            if ((a["language"],a["word"],a["gloss"],a["family"],d["sense"])!=(l,word,gloss,"et11:family:anim",gloss)
                or "unanim" not in d["formal_chain"] or a["authority"]!="exact_confirmed_archive_scope" or a["role"]=="base"
                or a.get("owner_derivative_rank_exclusion")):
                raise ValueError("exact formative scope drift: "+n)
            model=f"stage643:model:anim:{l}:latin-pivot:unanimus"
            if a["documented_model"] not in (None,model): raise ValueError("would displace verified model")
            group,=(r for r in old.values() if r["first_actual_blocker"]=="earliest_model_documentation_needed"
                    and n in r["scopes_awaiting_current_formative_proof"])
            seen[group["old_model"]]=group["scopes_awaiting_current_formative_proof"]
            rr=[editorial(*src,editors)] if src else []
            if i in els:rr.append(els[i])
            if l=="en":rr.append([URL,tar_name,adj_offset,adj_pin] if pos=="adj" else [URL,tar_name,offset,p])
            out.append(dict(archive_id=n,language=l,word=word,family=a["family"],lexeme=a["lexeme"],sense=a["sense"],exact_archive_POS=pos,
                first_component="uni-:one_mind_compound",stable_model=model,reference=[*rr,latinref],
                decision_reason="The first lexical model is the documented one-mind compound, before the later agreement noun. The recipient noun and adjective remain different scopes, and later routes are not used to inherit frequency.",
                previous_single_formative_blocker_group=group["old_model"],membership_unchanged=True,frequency_transferred=False,production_changed=False))
    if {n for a in seen.values() for n in a}!={q["archive_id"] for q in out}:raise ValueError("incomplete prior groups")
    rec=dict(exact_recipient_formations=8,formerly_first_blocker_groups=len(seen),not_independent_validation_or_final_group_closure=True,
        output_sha256=dump(w/(LABEL+".jsonl.gz"),out),production_changed=False)
    (w/(LABEL+"-receipt.json")).write_text(json.dumps(rec,indent=2,sort_keys=True)+"\n")
    print(rec)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for k in ("work","member","lewis","editors","spanish-native","gcide"):
        p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    run(a.work,a.member,a.lewis,a.editors,a.spanish_native,a.gcide)
