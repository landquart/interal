"""Bind reviewed Russian lexical heads to genuinely reconciled Russian POS counts."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from collections import Counter
from decimal import Decimal
from urllib.parse import quote
import gzip,json
from inventory_model_frequency_scopes import BASE_LOCK,digest,dump,sql
from recover_sharoff_ru_pos_strata import SOURCES,rounded_ipm
from review_frequency_model_frontier import recalc

def load(w,p,r,field):
    b=gzip.decompress((w/p).read_bytes())
    if sha256(b).hexdigest()!=json.loads((w/r).read_text())[field]:raise ValueError("locked source evidence changed")
    return list(map(json.loads,b.splitlines()))
def run(w,base,repo):
    if digest(base)!=BASE_LOCK:raise ValueError("changed lexical archive")
    hist=load(w,"russian-vasmer-classical-formation-chains.jsonl.gz","russian-vasmer-classical-formation-chains-receipt.json","output_sha256")
    raw=load(w,"sharoff-ru-pos-scope-observations.jsonl.gz","sharoff-ru-pos-receipt.json","sha256_decompressed_jsonl")
    pos={(r["archive_id"],r["approved_source_id"]):r for r in raw}
    cfg={r["id"]:r for r in json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"]}
    original={"ru/"+q["approved"]:q for q in SOURCES.values()}
    out=[];t=Counter();holds=[]
    with sql(base) as d:
        for h in hist:
            w0=h["word"]; i=h["archive_id"].split(":")[-1]
            a,=d.execute("SELECT payload FROM spelling_frequency WHERE language='ru' AND word=? AND mode='exact'",(w0,)).fetchone()
            observations=[];proven={}
            for x in json.loads(a)["observations"]:
                id=x["source"];lo=0;hi=x["upper_IPM"] if not any(q["match"]!="exact" for q in x["hits"]) else None
                q=pos.get((i,id))
                if q is not None:
                    if (q["word"],q["lexeme_id"],q["sense_id"])!=(w0,h["lexeme"],h["sense"]):
                        raise ValueError("unreconciled foreign lexical scope")
                    if q["source_status"]!="all_reconciled_frequency_at_requested_tag":
                        holds.append((w0,id,q["source_status"]))
                    else:
                        printed=rounded_ipm(q["measured_tag_count"],original[id]["denominator"])
                        lexical=[z for z in x["hits"] if z["spelling"]==w0 and z["match"]=="exact"]
                        if len(lexical)!=1 or Decimal(str(lexical[0]["ipm"]))!=printed or Decimal(q["approved_exact_ipm"])!=printed:
                            raise ValueError("allocated native noun/adjective must exactly reproduce its archived typed amount")
                        lo=float(printed)
                        if hi is not None:hi=lo
                        proven[id]=q["source_pos_rows"];t[id]+=1
                observations.append(dict(source=id,ipm=[lo,hi]))
            F,ipm=recalc(observations,cfg)
            if not F[0]>0:raise ValueError("documentary evidence alone cannot confer a positive corpus frequency")
            out.append(dict(scope=h["archive_id"],family=h["family"],language="ru",word=w0,lexeme=h["lexeme"],sense=h["sense"],
                F=F,weighted_ipm=ipm,first_component=h["first_component"],model=h["stable_model"],
                dictionary="https://gramota.ru/poisk?mode=slovari&query="+quote(w0),
                ipm_by_source=observations,raw_POS_loci=proven,
                sense_frequency_estimated=False,original_approved_frequencies_changed=False,representative=None))
    r=dict(positive_exact_lexical_F_scopes=len(out),positive_typed_original_source_lanes=dict(t),
       unbound_POS_or_source_rows=holds,output_sha256=dump(w/"russian-vasmer-classical-frequency-profiles.jsonl.gz",out),production_changed=False)
    (w/"russian-vasmer-classical-frequency-receipt.json").write_text(json.dumps(r,indent=2,ensure_ascii=False,sort_keys=True)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","base","repo"):p.add_argument("--"+x,type=Path,required=True)
    t=p.parse_args();run(t.work,t.base,t.repo)
