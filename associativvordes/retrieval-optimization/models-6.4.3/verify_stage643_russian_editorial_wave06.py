"""Rebind independently reviewed exact scopes against the pinned development replay."""
from argparse import ArgumentParser
import gzip
from hashlib import sha256,file_digest
import json
from pathlib import Path
import sqlite3

from audit_stage643_med_short_routes import DB_PIN,key,payload
from reopen_classical_model_chains import E,H,LS_PIN
from load_stage643_reviewed_model_batches import EXCLUSIONS

HEAD="9f9512e8a3c62bbc836ff5268798a9fd9f7a188b"
BLOCKERS_PIN="e2e68591bb882ab58f93def10f9cab9c9988ae664fcf48052d2341fdfacc82c4"

def digest(path):
    with path.open('rb') as f:
        return file_digest(f,"sha256").hexdigest()

def run(work,base,blockers,latin,cases,out,inputs):
    if digest(base)!=DB_PIN or digest(latin)!=LS_PIN:
        raise ValueError("archive or Lewis--Short edition drift")
    paths=dict(x.split("=",1) for x in inputs); paths={k:Path(v) for k,v in paths.items()}
    packet=json.loads(cases.read_text())
    review=packet["review"]; editions=packet["editions"]; meta=packet.get("metadata",{})
    indexes={r["scope"]:r for r in review}
    if len(indexes)!=len(review) or set(paths)!=editions.keys():
        raise ValueError("duplicate scope or mismatched input editions")
    pools={s:g["old_model"] for g in map(json.loads,payload(blockers,BLOCKERS_PIN,True).splitlines())
           for s in g["scopes_awaiting_current_formative_proof"] if g["first_actual_blocker"]=="earliest_model_documentation_needed"}
    excludes=set()
    for name in EXCLUSIONS:
        with gzip.open(work/name,"rt") as f:
            excludes.update((r["language"],key(r["word"])) for r in map(json.loads,f))
    nodes={}
    ids={node for q in review for node in q.get("latin_ids",[])}
    for m in E.finditer(latin.read_bytes()):
        i=m[1].decode()
        if i not in ids:
            continue
        nodes[i]=dict(node=i,head=H.search(m[0])[1].decode(),sha256=sha256(m[0]).hexdigest())
    if nodes.keys()!=ids:
        raise ValueError("incomplete exact Latin source anchors")
    raw={}
    for name,p in paths.items():
        if digest(p)!=editions[name]:
            raise ValueError("recipient edition drift")
        ids={(q["line"],q["raw_sha256"]) for q in review if q["edition"]==name}
        lines={i for i,h in ids}
        with gzip.open(p,"rb") as f:
            for i,b in enumerate(f,1):
                if i not in lines:
                    continue
                h=sha256(b).hexdigest()
                if (i,h) not in ids:
                    raise ValueError("exact article byte drift")
                raw[name,i]=json.loads(b); lines.remove(i)
                if not lines:
                    break
        if lines:
            raise ValueError("missing exact articles")
    med={}
    if any((q.get("editorial_locator") or {}).get("kind")=="MED" for q in review):
        med_pin="fa3f9188cf075152e86014604036012d8074bb1cb8f1e3d932f3d74e7cb949e0"
        med={r["scope"]:r for r in map(json.loads,payload(work/"stage643-med-extended-active-routes.jsonl.gz",med_pin,True).splitlines())}
    records=[]
    with sqlite3.connect(base.resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as db:
        for i,q in sorted(indexes.items()):
            w,la,pos=q["word"],q["language"],q["pos"]
            family="et11:family:"+q["family"]
            a=db.execute("select family,language,word,lexeme_id,sense_id,role,model_id,status,payload from archival_diagnostic where id=? and split='development'",(i,)).fetchone()
            if (not a or a[:3]!=(family,la,w) or a[5]=="base" or a[6:8]!=(pools.get(i),"derivative_working_only")
                or (la,key(w)) in excludes):
                raise ValueError("scope is no longer an admissible pending development record: "+i)
            a_meta=json.loads(a[-1]); n=raw[q["edition"],q["line"]]; s=n["senses"][q["slot"]]
            gloss=q["gloss"]; native_gloss=q.get("native_gloss",gloss); bridge=q.get("identity_bridge")
            if (a_meta.get("source_status")!="confirmed" or a_meta["gloss"]!=gloss
                or (n["word"],n["lang_code"],n["pos"])!=(w,la,pos) or native_gloss not in s.get("glosses",[])
                or s.get("form_of") or s.get("alt_of") or (native_gloss!=gloss and not bridge)):
                raise ValueError("archive/native head or reading changed: "+i)
            refs=q["publishers"]
            if not refs or any(not ref.startswith("https://") for ref in refs) or not q["reason"]:
                raise ValueError("missing editorial warrant: "+i)
            locator=q.get("editorial_locator")
            if locator and locator.get("kind")=="MED":
                row=med.get(i,{})
                links=[x for x in row.get("entries",[]) if x["entry"]==locator["entry"] and not x["flags"]
                       and x["pos"]==[{"noun":"noun","adj":"adjective","verb":"verb"}[pos]]]
                if row.get("old_model")!=a[6] or len(links)!=1 or row.get("word")!=w:
                    raise ValueError("MED head, POS or current archive route changed: "+i)
                locator={"kind":"MED",**links[0]}
            r=dict(scope=i,family=family,language=la,word=w,lexeme=a[3],sense=a[4],role=a[5],old_model=a[6],base_status=a[7],gloss=gloss,
                documented_model=f"stage643:model:{q['family']}:{la}:{q['suffix']}",documented_first_component=q["component"],
                development_only=True,authority="exact_confirmed_archive_scope",frequency_F=None,
                source=dict(publisher=refs[0],publishers=refs,native_edition_sha256=editions[q["edition"]],line=q["line"],slot=q["slot"],
                 raw_sha256=q["raw_sha256"],native_gloss=native_gloss,identity_bridge=bridge,earlier=[nodes[x] for x in q.get("latin_ids",[])],
                 latin_edition_sha256=LS_PIN,additional_editorial_locator=locator),decision_reason=q["reason"])
            records.append(r)
    result=dict(head=HEAD,archival_blocker_input_sha256=BLOCKERS_PIN,review_case_file_sha256=digest(cases),cohort_metadata=meta,
        records=records,bindings=len(records),production_changed=False,global_representative_certified=False,
        membership_changed=False,frequency_changed=False,applied_to_experimental_registry=False)
    out.write_text(json.dumps(result,sort_keys=True,ensure_ascii=False,indent=2)+"\n")
    print(len(records))
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","base","blockers","latin","cases","out"):
        p.add_argument("--"+n,type=Path,required=True)
    p.add_argument("--input",dest="inputs",action="append",required=True)
    run(**vars(p.parse_args()))
