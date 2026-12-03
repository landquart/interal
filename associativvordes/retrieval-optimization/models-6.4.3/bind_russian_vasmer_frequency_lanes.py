"""Bind reviewed Russian lexical heads to genuinely reconciled Russian POS counts."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from collections import Counter,defaultdict
from decimal import Decimal
from urllib.parse import quote
import gzip,json
from inventory_model_frequency_scopes import BASE_LOCK,digest,dump,sql
from verified_frequency_packet import verify
from recover_sharoff_ru_pos_strata import SOURCES,rounded_ipm
from review_frequency_model_frontier import recalc

def load(w,p,r,field):
    b=gzip.decompress((w/p).read_bytes())
    if sha256(b).hexdigest()!=json.loads((w/r).read_text())[field]:raise ValueError("locked source evidence changed")
    return list(map(json.loads,b.splitlines()))
CURRENT_RU_PIN="86a781a5685d614efd439e326eed0bf0ad9cda9f67b854f8b6c93212c5345b3e"
def run(w,base,repo,native=None,prefix=False,contact_history=False,scrib_history=False,cross_pivots=False,natio_inter=False,struct_history=False,documentary_packet=None):
    if digest(base)!=BASE_LOCK:raise ValueError("changed lexical archive")
    key="known-classical-prefix-direct-archived-scopes" if prefix else "russian-vasmer-classical-formation-chains"
    output="russian-strict-prefix-original-frequency-profiles" if prefix else "russian-vasmer-classical-frequency-profiles"
    receipt="russian-strict-prefix-original-frequency-profiles-receipt" if prefix else "russian-vasmer-classical-frequency-receipt"
    if contact_history:
        key="contactus-contagio-shared-first-history"
        output="russian-contact-lineage-original-frequencies"
        receipt=output+"-receipt"
    if scrib_history:
        key="scrib-explicit-prefix-recipient-histories"
        output="russian-scrib-explicit-prefix-original-frequencies"
        receipt=output+"-receipt"
    if cross_pivots:
        key="cross-recipient-pinned-latent-classical-pivots"
        output="russian-cross-recipient-pivots-original-frequencies"
        receipt=output+"-receipt"
    if natio_inter:
        key="natio-and-inter-exact-scope-models"
        output="russian-natio-inter-original-frequencies"
        receipt=output+"-receipt"
    if struct_history:
        key="structura-independent-historical-branch-scopes"
        output="russian-struct-branch-original-frequencies"
        receipt=output+"-receipt"
    if documentary_packet:
        key=verify(w,documentary_packet)
        output="russian-"+key+"-original-frequencies"
        receipt=output+"-receipt"
    hist=[r for r in load(w,key+".jsonl.gz",key+"-receipt.json","output_sha256") if r["language"]=="ru"]
    raw=load(w,"sharoff-ru-pos-scope-observations.jsonl.gz","sharoff-ru-pos-receipt.json","sha256_decompressed_jsonl")
    pos={(r["archive_id"],r["approved_source_id"]):r for r in raw}
    archive_words={v["word"] for v in hist}
    independently_current=defaultdict(list)
    if len(hist)>10 and native is None:raise ValueError("expanded lanes require the pinned current lexical edition")
    if native:
        if digest(native)!=CURRENT_RU_PIN:raise ValueError("modern Russian head source drift")
        with gzip.open(native,"rb") as f:
            for n,b in enumerate(f,1):
                a=json.loads(b);wrd=a.get("word")
                if a.get("lang_code")!="ru" or wrd not in archive_words:continue
                spans=[i for i,s in enumerate(a.get("senses",())) if s.get("glosses") and not s.get("form_of") and not s.get("alt_of")]
                if spans:independently_current[wrd,a.get("pos")].append([n,sha256(b).hexdigest(),spans])
        if n!=443260:raise ValueError("incomplete original modern lexical edition")
    known_ids={"2534","4483","5658","7687","1390","8005","1660","12751","11354","8004"}

    cfg={r["id"]:r for r in json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"]}
    original={"ru/"+q["approved"]:q for q in SOURCES.values()}
    out=[];t=Counter();holds=[]
    with sql(base) as d:
        for h in hist:
            w0=h["word"]; i=h["archive_id"].split(":")[-1]
            a,=d.execute("SELECT payload FROM spelling_frequency WHERE language='ru' AND word=? AND mode='exact'",(w0,)).fetchone()
            archived_pos={z["grammatical_scope"] for (aid,_),z in pos.items() if aid==i}
            targets=[p for p in archived_pos if p in {"noun","adj","verb","adv"}]
            m=independently_current.get((w0,targets[0]),[]) if len(targets)==1 else []
            if i not in known_ids and len(m)!=1:
                holds.append((w0,"published_modern_lexical_head","missing_or_homographic_current_word_POS"));continue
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
            if not F[0]>0:
                holds.append((w0,"published_POS_frequency","no_positive_original_named_scope"));continue
            out.append(dict(scope=h["archive_id"],family=h["family"],language="ru",word=w0,lexeme=h["lexeme"],sense=h["sense"],
                F=F,weighted_ipm=ipm,first_component=h["first_component"],model=h["stable_model"],
                dictionary="https://gramota.ru/poisk?mode=slovari&query="+quote(w0),
                ipm_by_source=observations,raw_POS_loci=proven,
                **({"independent_current_head_locus":m[0]} if m else {}),
                sense_frequency_estimated=False,original_approved_frequencies_changed=False,representative=None))
    r=dict(positive_exact_lexical_F_scopes=len(out),positive_typed_original_source_lanes=dict(t),
       unbound_POS_or_source_rows=holds,output_sha256=dump(w/(output+".jsonl.gz"),out),production_changed=False)
    (w/(receipt+".json")).write_text(json.dumps(r,indent=2,ensure_ascii=False,sort_keys=True)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","base","repo"):p.add_argument("--"+x,type=Path,required=True)
    p.add_argument("--native",type=Path)
    p.add_argument("--prefix",action="store_true")
    p.add_argument("--contact-history",action="store_true")
    p.add_argument("--scrib-history",action="store_true")
    p.add_argument("--cross-pivots",action="store_true")
    p.add_argument("--natio-inter",action="store_true")
    p.add_argument("--struct-history",action="store_true")
    p.add_argument("--documentary-packet")
    t=p.parse_args();run(t.work,t.base,t.repo,t.native,t.prefix,t.contact_history,t.scrib_history,t.cross_pivots,t.natio_inter,t.struct_history,t.documentary_packet)
