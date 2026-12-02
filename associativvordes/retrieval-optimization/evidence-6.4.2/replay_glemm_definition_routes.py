"""Verify GLeMM row identity, orientation and written hypotheses against original bytes."""
from argparse import ArgumentParser
import bz2
from collections import Counter,defaultdict
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import sqlite3
import unicodedata as U
from zipfile import ZipFile
from intake_stage642 import dump

MAP={"de":"deu","en":"eng","es":"esp","fr":"fra","it":"ita","ru":"rus"}
TOKEN=re.compile(r"[\w\u0300-\u036f]+",re.UNICODE)
def fold(w):
    return U.normalize("NFC",w).lower()

def run(work,glemm):
    old=gzip.decompress((work/"additional-evidence-triage.jsonl.gz").read_bytes())
    pin=json.loads((work/"additional-evidence-triage-receipt.json").read_text())
    if sha256(old).hexdigest()!=pin["output_uncompressed_sha256"]:raise ValueError("candidate intake changed")
    scope=[r for r in map(json.loads,old.splitlines()) if r["study_disposition"] in {"morphology_no_direction","supplementary_needs_scope"}]
    if len(scope)!=3039:raise ValueError("incomplete cohort")
    wanted=defaultdict(set);pending=[]
    with sqlite3.connect((work/"experimental-evidence.sqlite").resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as d:
        for r in scope:
            q,l,w=(r[k] for k in ("query","language","word"))
            for m, rows in r["source_modes"].items():
                for layer,h in rows:
                    if layer not in {"anchored_glemm_definitions","supplementary_routes"}:continue
                    (data,)=d.execute("SELECT payload FROM search_evidence WHERE (query,language,word,layer,witness_sha)=(?,?,?,?,?)",(q,l,w,layer,h)).fetchone()
                    if sha256(data.encode()).hexdigest()!=h:raise ValueError("witness bytes mismatch")
                    p=json.loads(data)
                    if layer=="anchored_glemm_definitions":
                        s=p["source"]; seed=p["seed"]
                        (prior_word,)=d.execute("SELECT word FROM archive_evidence WHERE id=?",(seed["source_record_id"],)).fetchone()
                        cols=[i for i in (0,2) if fold(prior_word)==fold(s["values"][i]) and fold(w)==fold(s["values"][2-i])]
                        spec=[(s["line"],s["sha256"],s["values"],cols[0] if len(cols)==1 else None,seed)]
                    else:
                        spec=[(x["witness"]["line"],x["witness"]["raw_sha256"],x["witness"]["fields"],
                              x["witness"]["anchor_column"],x["witness"]["anchor"]) for x in p["witnesses"] if x["mode"]=="glemm_explicit_definition"]
                    if not spec:pending.append((q,l,w,h,layer,None))
                    for loc,rh,field,ac,a in spec:
                        wanted[l].add(loc)
                        pending.append((q,l,w,h,layer,(loc,rh,field,ac,a)))
    pins={};opened={}
    with ZipFile(glemm) as z:
        for l,lines in wanted.items():
            path=f"GLeMM/{MAP[l]}/defs.tsv.bz2";b=z.read(path);pins[l]={"member":path,"source_sha256":sha256(b).hexdigest()}
            with bz2.BZ2File(io.BytesIO(b)) as f:
                for n,line in enumerate(f,1):
                    if n not in lines:continue
                    opened[l,n]=(sha256(line).hexdigest(),line.decode().rstrip("\r\n").split("\t"))
            if len([i for j,i in opened if j==l])!=len(lines):raise ValueError("missing original source rows")
    out=[];counts=Counter()
    for q,l,w,h,layer,data in pending:
        if data is None:
            state="not_glemm_use_historical_study"
            item={}
        else:
            line,digest,fields,ac,anchor=data
            if opened[l,line]!=(digest,fields) or len(fields)!=9 or ac not in {0,2,None}:raise ValueError(f"{l}/{line}: wrong source row or direction key")
            declared,_,derived,_,stem,_,_,definition,normalized=fields
            exact=ac in (0,2) and fold(w)==fold(fields[2-ac])
            from_defined_to_base=ac==2
            archived_ids={k:anchor[k] for k in ("lexeme_id","sense_id","source_record_id") if k in anchor}
            normalized_tokens=TOKEN.findall(fold(normalized))
            needle=TOKEN.findall(fold(declared))
            literal=bool(needle) and any(normalized_tokens[i:i+len(needle)]==needle for i in range(len(normalized_tokens)))
            if not exact:state="source_pair_does_not_bind_current_target_and_anchor"
            elif from_defined_to_base:state="reverse_definition_not_derivational_proof"
            elif not literal:state="definition_does_not_explicitly_lexicalize_anchor"
            elif not archived_ids:state="explicit_definition_needs_exact_archived_anchor"
            else:state="exact_prior_anchor_and_literal_definition_needs_independent_article"
            item={"archive_line":line,"raw_sha256":digest,"fields":fields,"anchor_column":ac,"anchor":anchor}
        counts[l,state]+=1
        out.append({"query":q,"language":l,"word":w,"input_witness_sha256":h,"input_layer":layer,
           "source":item,"status":state,"membership_status":"insufficient","membership_changed":False})
    report={"pairs":len(scope),"records":len(out),"exact_glemm_rows":len(opened),
        "counts":[[l,s,n] for (l,s),n in sorted(counts.items())],"source_pins":pins,
        "output_uncompressed_sha256":dump(work/"glemm-definition-route-replay.jsonl.gz",out),
        "published_memberships_changed":0}
    (work/"glemm-definition-route-receipt.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print(report)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","glemm"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args()
    run(a.work,a.glemm)
