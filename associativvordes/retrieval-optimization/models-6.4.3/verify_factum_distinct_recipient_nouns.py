"""Attest nominal factum in English fact and Spanish hecho, not Italian fatto adj."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from itertools import islice
import gzip,json
from audit_remaining_earliest_source_paths import locked
from inventory_model_frequency_scopes import MEMBER_LOCK,digest,dump,sql
from reopen_classical_model_chains import E,H,LS_PIN,LS_URL,latin
from verify_manufactura_recipient_cohort import editorial

LABEL="factum-distinct-substantivized-recipient-nouns"
ES_PIN="206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1"
CASES={
 "1114":("en","fact","Something actual as opposed to invented.",[
  ("en.html","ec36bc1ffd4b1d068588735427023ec45e7cceb0c5b286f326560978cf6a0c15","https://www.ahdictionary.com/word/search.html?q=fact",("Something demonstrated to exist or known to have existed","Latin factum, deed"))]),
 "1303":("es","hecho","act, deed",[
  ("es-dicca.html","5edf78e1cefdc4cfd65d7765cc0f5ff27a0efb269a9599495bcc45e6621f09bd","https://ghcl.ub.edu/diccaxv/dictionary/ViewLema/10765",("Del latín FACTUM","Hecho nombre substantivo. factum","Resultado de la actuación de una persona"))]),
}
IT0=("it-adj.html","c84089a22b54b3c8359f56e9b177858a25416207038d195424b3eb7a00570766",
 "https://www.treccani.it/vocabolario/fatto1/",("agg. [part. pass.","Fabbricato, costruito"))
IT1=("it-noun.html","1074596fcc88ad649b816b79afd79c0b5e3b16ccc3d4f11ce39e9cc4f7c06690",
 "https://www.treccani.it/vocabolario/fatto2/",("s. m.","factum, propr. part. pass. sostantivato","Avvenimento, azione, fenomeno"))

def run(w,member,lewis,editors,spanish_native):
    if (digest(member),digest(lewis),digest(spanish_native)) != (MEMBER_LOCK,LS_PIN,ES_PIN):
        raise ValueError("pinned edition changed")
    it=[editorial(*ref,editors) for ref in (IT0,IT1)]
    with gzip.open(spanish_native,"rb") as f: lines=list(islice(f,41552,41555))
    es,adj,verb=map(json.loads,lines)
    if [(x["word"],x["lang_code"],x["pos"]) for x in (es,adj,verb)]!=[("hecho","es",p) for p in ("noun","adj","verb")] or es["senses"][0]["glosses"]!=["Acción u obra producida."]:
        raise ValueError("Spanish original archive must separate noun, adjective and participle entries")
    es_ref=[["https://es.wiktionary.org/wiki/hecho",ES_PIN,41553,sha256(lines[0]).hexdigest(),0]]
    ids={b"n17516",b"n17531",b"n17533",b"n17534"}
    ls={m[1]:m[0] for m in E.finditer(lewis.read_bytes()) if m[1] in ids}
    expected={b"n17516":"facio",b"n17531":"factor",b"n17533":"factum",b"n17534":"factura"}
    if {k:latin(H.search(v)[1].decode()) for k,v in ls.items()}!=expected or b"<gen>n.</gen>" not in ls[b"n17533"] or b"<ref targOrder=\"U\">facio</ref>" not in ls[b"n17533"]:
        raise ValueError("Latin nominal participial pivot not securely numbered")
    cl=[LS_URL,[[k.decode(),sha256(ls[k]).hexdigest()] for k in (b"n17516",b"n17533")]]
    arc=locked(w,"integrated-model-scope-evidence.jsonl.gz","integrated-model-scope-evidence-receipt.json","scope_sha256")
    old=locked(w,"stage643-exclusive-outstanding-evidence.jsonl.gz","stage643-exclusive-outstanding-evidence-receipt.json","output_sha256")
    out=[]; seen=set()
    with sql(member) as conn:
        old_adj,=conn.execute("SELECT id FROM archive_evidence WHERE id='1349' AND pos='adj' AND archive_status='confirmed'").fetchall()
        if old_adj[0]!="1349" or arc["et11:membership:1349"]["documented_model"] is not None:
            raise ValueError("Italian scope differs; noun must not override its original category")
        for i,(l,word,gloss,refs) in CASES.items():
            n="et11:membership:"+i
            a=arc[n]
            data,=conn.execute("SELECT document_json FROM archive_evidence WHERE id=? AND pos='noun' AND archive_status='confirmed'",(i,)).fetchall()
            d=json.loads(data[0]); form=d["formal_chain"]
            if (a["language"],a["word"],a["gloss"],a["family"],d["sense"])!=(l,word,gloss,"et11:family:fac",gloss) or "factum" not in form.lower() or a["role"]=="base" or a["authority"]!="exact_confirmed_archive_scope" or a.get("owner_derivative_rank_exclusion"):
                raise ValueError("exact formative scope drift: "+n)
            m=f"stage643:model:fac:{l}:latin-pivot:factum-nominalization"
            if a["documented_model"] not in (None,m): raise ValueError("would displace verified model: "+n)
            rr=[editorial(*ref,editors) for ref in refs]
            if l=="es": rr.extend(es_ref)
            row,=[o for o in old.values() if o["first_actual_blocker"]=="earliest_model_documentation_needed" and o["scopes_awaiting_current_formative_proof"]==[n]]
            if row["old_model"] in seen: raise ValueError("duplicate group transition")
            seen.add(row["old_model"])
            extra=" Do not assert on this evidence whether English directly borrowed it or used French mediation." if l=="en" else ""
            out.append(dict(archive_id=n,language=l,word=word,family=a["family"],lexeme=a["lexeme"],sense=a["sense"],exact_archive_POS="noun",
                first_component="factum_nominalization",stable_model=m,reference=[*rr,cl],numbered_latin_head="factum n17533",
                decision_reason="The exact noun follows Latin substantivized factum. It is not the independent agent factor, action noun factura, or merely an unlexicalized adjective/participle."+extra,
                previous_single_formative_blocker_group=row["old_model"],membership_unchanged=True,frequency_transferred=False,production_changed=False))
    rec=dict(exact_noun_formations=len(out),formerly_single_blocker_groups=len(seen),not_independent_validation_or_final_group_closure=True,production_changed=False,
        not_adjudicated_it_fatto_archive_adjective=dict(archived_scope="et11:membership:1349",publishers_separate_noun_and_adj=it),
        output_sha256=dump(w/(LABEL+".jsonl.gz"),out))
    (w/(LABEL+"-receipt.json")).write_text(json.dumps(rec,indent=2,sort_keys=True)+"\n")
    print(rec)
if __name__=="__main__":
    p=ArgumentParser()
    for k in ("work","member","lewis","editors","spanish-native"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();run(a.work,a.member,a.lewis,a.editors,a.spanish_native)
