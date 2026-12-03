"""Attest the documented death compound, not the comparative vivifico lane."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json,tarfile
from audit_english_gcide_historical_cues import ARCH,ENT,ETY,POS,URL,text
from audit_remaining_earliest_source_paths import locked
from inventory_model_frequency_scopes import MEMBER_LOCK,digest,dump,sql
from reopen_classical_model_chains import E,H,LS_PIN,LS_URL,latin
from verify_manufactura_recipient_cohort import editorial

LABEL="mortifico-death-compound-recipient-branches"
CASES={
 "1210":("en","mortification","noun","The act of mortifying.",[
  ("en-verb.html","11b71af23ffb7f9734f1eceb03bf2ca944d4608ac178e9160a44f69f3c81820f","https://www.ahdictionary.com/word/search.html?q=mortify",("Latin mortificāre","mors, mort-, death"))]),
 "1294":("fr","mortification","noun","État d’un tissu ou d’un organe qui se décompose et devient comme mort.",[
  ("fr.html","301b88bbbd2bda55c3e12f34a8ea35671a781244f81004979c515192161abe33","https://www.cnrtl.fr/etymologie/mortification",("1552 «état d'un tissu","Paré","Empr. au lat. mortificatio","terme de méd.")),
  ("fr-definition.html","deb9395fb69a2dd500eb6b2038aafb0cb3edebe19249918688918b77a53e1559","https://www.cnrtl.fr/definition/mortification",("se décompose et devient comme mort",))]),
 "1388":("it","mortificare","verb","abbattere moralmente qualcuno con dei rimproveri",[
  ("it.html","48054a3bb7585c222435e2a4cf06b6c00f5b93873e604ff6836dc821b1651058","https://www.treccani.it/vocabolario/mortificare/",("eccles., mortificare","comp. di mors mortis","rattristare con parole, rimproveri"))]),
}
LAT=("la.html","5ac37089a5280c1f312ec1d299cba5759227d7dc6fb92f3c4850c4ff26f3613b",
 "https://logeion.org/mortifico",("mortĭfĭcō, āre (mors, facio)",))
LN=("la-noun.html","3337327daf7530c587630eb45b293d2844ecc9aab28b895944f52793f619209c",
 "https://logeion.org/mortificatio",("mortĭfĭcātĭo, ōnis, f. [mortifico]","a killing, death"))

def run(w,member,lewis,editors,gcide):
    if (digest(member),digest(lewis),digest(gcide))!=(MEMBER_LOCK,LS_PIN,ARCH):
        raise ValueError("pinned edition changed")
    g=[editorial(*c,editors) for c in (LAT,LN)]
    name,offset,pin="gcide-0.54/CIDE.M",2602032,"489757cfddc192afcc335195c2b992679901c29cbce799ddfb3812d47527794a"
    with tarfile.open(gcide,"r:xz") as tree: raw=tree.extractfile(name).read()
    first=ENT.match(raw,offset); nxt=ENT.search(raw,first.end()) if first else None
    data=raw[offset:nxt.start()] if nxt else b""
    if sha256(data).hexdigest()!=pin or text(first[1])!="Mortification" or text(POS.search(data)[1])!="n." or "fr. L. mortificatio" not in text(ETY.search(data)[1]) or "The act of mortifying" not in text(data):
        raise ValueError("English original noun or documentary reading drift")
    en_ref=[URL,name,offset,pin]
    ids={b"n29724",b"n29740",b"n29741",b"n29742"}
    ls={m[1]:m[0] for m in E.finditer(lewis.read_bytes()) if m[1] in ids}
    expected={b"n29724":"mors",b"n29740":"mortificatio",b"n29741":"mortifico",b"n29742":"mortificus"}
    if {k:latin(H.search(v)[1].decode()) for k,v in ls.items()}!=expected or b"<etym>mortifico</etym>" not in ls[b"n29740"] or b"<etym>mors - facio</etym>" not in ls[b"n29742"]:
        raise ValueError("Latin nominal and lexical compound evidence no longer distinguishes the death branch")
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
            if (a["language"],a["word"],a["gloss"],a["family"],d["sense"])!=(l,word,gloss,"et11:family:fac",gloss) or "mortific" not in form.lower() or a["role"]=="base" or a["authority"]!="exact_confirmed_archive_scope" or a.get("owner_derivative_rank_exclusion"):
                raise ValueError("exact formative scope drift: "+n)
            m=f"stage643:model:fac:{l}:latin-pivot:mortifico"
            if a["documented_model"] not in (None,m): raise ValueError("would displace verified model: "+n)
            rr=[editorial(*ref,editors) for ref in refs]
            if l=="en": rr.append(en_ref)
            row,=[o for o in old.values() if o["first_actual_blocker"]=="earliest_model_documentation_needed" and o["scopes_awaiting_current_formative_proof"]==[n]]
            if row["old_model"] in seen: raise ValueError("duplicate group transition")
            seen.add(row["old_model"])
            extra=" The archive's appended vivificare comparison is not a donor; Treccani names the exact reproach/shame reading in sense 3." if l=="it" else ""
            out.append(dict(archive_id=n,language=l,word=word,family=a["family"],lexeme=a["lexeme"],sense=a["sense"],exact_archive_POS=pos,
                first_component="morti-:lexical_compound",stable_model=m,reference=[*rr,*g,cl],
                decision_reason="The exact scope reaches the historico-lexical death compound in Late Latin mortifico, documented with the predicate and its mortificatio noun. The editors differ in whether to expose mortificus as a verbal intermediary but both anchor the compound in mors plus facio. The opposite life branch is not assigned."+extra,
                previous_single_formative_blocker_group=row["old_model"],membership_unchanged=True,frequency_transferred=False,production_changed=False))
    rec=dict(exact_recipient_formations=len(out),formerly_single_blocker_groups=len(seen),not_independent_validation_or_final_group_closure=True,production_changed=False,
        not_adjudicated_es_mortificar_exact_anatomical_loss_of_vitality="Current publisher has bodily penance, not the exact historical medical scope.",
        output_sha256=dump(w/(LABEL+".jsonl.gz"),out))
    (w/(LABEL+"-receipt.json")).write_text(json.dumps(rec,indent=2,sort_keys=True)+"\n")
    print(rec)
if __name__=="__main__":
    p=ArgumentParser()
    for k in ("work","member","lewis","editors","gcide"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();run(a.work,a.member,a.lewis,a.editors,a.gcide)
