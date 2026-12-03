"""Verify one shared Latin parent without copying meaning or POS across English derivatives."""
from argparse import ArgumentParser
from hashlib import sha256
import json,tarfile
from pathlib import Path
from audit_english_gcide_historical_cues import ARCH,ENT,POS,URL,text
from inventory_stage643_exact_remaining_work import locked
from inventory_model_frequency_scopes import digest,dump
from reopen_classical_model_chains import E,H,LS_PIN,LS_URL,latin
from verify_manufactura_recipient_cohort import editorial

LABEL="shared-injuria-and-clamor-exact-english-readings"
SOURCES={
 "5717":("jur","injure","verb",0,"To wound or cause physical harm to a living creature.",
  ("n23517","n23522"),"c36d837ebff9c3a3f084c457acec9a5960aa3321ffb8c1bda17e624e21b8074d",("To cause physical harm to; hurt","from Latin iniūriārī","from iniūria")),
 "5719":("jur","injury","noun",3,"Injustice.",
  ("n23517","n23522"),"ec4e6b113c15e0f462aa1bb903a198b4ffe445f0a09d6436736f5602b7856e04",("from Latin iniūria, a wrong, injustice","in-, not")),
 "5720":("jur","injurious","adj",0,"Causing physical harm or injury; harmful, hurtful.",
  ("n23521","n23517","n23522"),"2552bc5c15f844909741036e2fc6e5c55686adcba718492de7764ee64a96655b",("Causing or tending to cause injury; harmful",)),
 "2725":("clam","clamor","verb",0,"To cry out or demand.",
  ("n8479","n8478"),"36becc3e4fcd382c3378f0f04866db4afe1138ecf61334ba568d0b578c160bfd",("To make a loud sustained noise or outcry","To make insistent demands","from Latin clāmor")),
}

def injustice_original_dictionary(source):
    if digest(source)!=ARCH:raise ValueError("wrong independent edition")
    name,offset,pin="gcide-0.54/CIDE.I",1469732,"b82441996f096acc4a069177d417e6bdc07b30652da52f8273efc5b22c3ab5ae"
    with tarfile.open(source,"r:xz") as tree: raw=tree.extractfile(name).read()
    first=ENT.match(raw,offset); nxt=ENT.search(raw,first.end()) if first else None
    data=raw[offset:nxt.start()] if nxt else b""
    desc=text(data)
    if sha256(data).hexdigest()!=pin or text(first[1])!="Injury" or text(POS.search(data)[1])!="n." or \
       "the intentional doing of wrong" not in desc or "wrong; evil; injustice." not in desc:
        raise ValueError("injury as old injustice not supported in the exact original noun article")
    return [URL,name,offset,pin]

def run(w,native,lewis,editors,gcide):
    scopes={"et11:membership:"+i for i in SOURCES}
    allowed={r["id"] for q in locked(w,"archival-model-scopes-4362.jsonl.gz","scope-intake-receipt.json","scope_sha256")
             for r in q["archive_scope_rows"] if r["id"] in scopes and r["input_partition"]=="development"}
    if allowed!=scopes:raise ValueError("scope outside development")
    archive={q["scope"]:q for q in locked(w,"integrated-model-scope-evidence.jsonl.gz","integrated-model-scope-evidence-receipt.json","scope_sha256")
              if q["scope"] in allowed or (q["family"],q["language"],q["word"])==("et11:family:clam","en","clamour")}
    native_rows={q["archive_id"]:q for q in locked(native,"classical-exact-model-route-evidence.jsonl.gz","classical-model-route-receipt.json","exact_route_sha256")
                 if q["archive_id"] in allowed}
    parent=[q for q in archive.values() if q["word"]=="clamour"]
    if len(parent)!=1 or (parent[0]["documented_model"],parent[0]["documented_first_component"])!=("stage643:model:clam:en:latin-pivot:clamor","-or"):
        raise ValueError("known relative clamor noun model changed")
    if digest(lewis)!=LS_PIN:raise ValueError("wrong Latin edition")
    ids={z for r in SOURCES.values() for z in r[5]}
    lat={m[1].decode():m[0] for m in E.finditer(lewis.read_bytes()) if m[1].decode() in ids}
    if set(lat)!=ids or b"<etym>2. in-jus</etym>" not in lat["n23522"] or b"<etym>clamo</etym>" not in lat["n8479"]:
        raise ValueError("expected separate Latin lineages")
    historical=[LS_URL,"n23522",sha256(lat["n23522"]).hexdigest()]
    out=[]
    for i,(family,word,pos,slot,gloss,chain,pin,cues) in sorted(SOURCES.items()):
        s="et11:membership:"+i
        r,a=archive[s],native_rows[s]
        if (r["family"],r["language"],r["word"],r["gloss"],r["authority"])!=(f"et11:family:{family}","en",word,gloss,"exact_confirmed_archive_scope") or r["role"]=="base" or r.get("owner"):
            raise ValueError("different already admitted reading")
        if (a["word"],a["lexeme"],a["sense"],a["archived_pos"],a["native_locus"][2])!=(word,r["lexeme"],r["sense"],pos,slot):
            raise ValueError("unexpected sense or archival POS")
        if tuple(z["entry"] for z in a["classical_chain"])!=chain or any(sha256(lat[z["entry"]]).hexdigest()!=z["byte_sha256"] or
             latin(H.search(lat[z["entry"]])[1].decode())!=latin(z["word"]) for z in a["classical_chain"]):
            raise ValueError("changed historical lineage")
        publisher=editorial(word+".html",pin,"https://www.ahdictionary.com/word/search.html?q="+word,cues,editors)
        refs=[publisher,a["native_locus"],*[[LS_URL,z["entry"],z["byte_sha256"]] for z in a["classical_chain"]]]
        if i=="5719":
            refs.append(injustice_original_dictionary(gcide))
        component,model,reason=(
            ("in-","stage643:model:jur:en:prefix:negative:in",
             "Separate exact lexical slots trace iniuria and iniurius to the earliest Latin negative prefix before jus. Physical harm and injustice are distinct meanings; the intermediary source disagreement on the English verb is not earlier than their shared Latin parent.")
            if family=="jur" else ("-or","stage643:model:clam:en:latin-pivot:clamor",
             "The ordinary verb of crying or demanding word continues the established clamor noun branch. The rare homographic verb meaning silence is not included."))
        if r["documented_model"] not in (None,model):raise ValueError("cannot replace an established model")
        out.append(dict(archive_id=s,family=r["family"],language="en",word=word,lexeme=r["lexeme"],sense=r["sense"],
           first_component=component,stable_model=model,reference=refs,decision_reason=reason,
           no_membership_or_frequency_transferred=True,production_changed=False))
    rc=dict(working_scope_count=len(out),new_memberships=0,frequencies_transferred=0,
        shared_verified_injuria_ancestor=historical,production_changed=False,output_sha256=dump(w/(LABEL+".jsonl.gz"),out))
    (w/(LABEL+"-receipt.json")).write_text(json.dumps(rc,sort_keys=True,indent=2)+"\n")
    print(rc)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","native","lewis","editors","gcide"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    run(a.work,a.native,a.lewis,a.editors,a.gcide)
