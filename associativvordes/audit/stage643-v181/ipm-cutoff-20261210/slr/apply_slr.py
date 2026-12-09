#!/usr/bin/env python3
import argparse,sys,json,math,gzip
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from apply_bounds import apply,need,sha
from build_slr import SID,BASE,APP,RAW,DEN,PINS,ARTIFACTS,bkey,inflections,read_approved

def audit(a,manifest,manifest_path):
    p=manifest_path.parent.parent/"stanza-es-contributors-full-june2026-all-receipt.json"
    h=json.loads(p.read_text())
    need(sha(p)==a["sources"][SID]["historical_receipt_sha256"] and h["byte_identical_to_locked_approved_file"] and h["complete_input_replayed"] and h["locked_approved_file_sha256"]==APP and h["approved_total_lemma_rows"]==64322,"historical SLR replay")
    need(manifest[SID]["sha256"]==RAW and manifest[SID]["adapted_sha256"]==APP,"source identity")
    need(a["dictionary_artifacts"]=={str(k):v for k,v in ARTIFACTS.items()},"dictionary source lock")

def row(p,r,cfg,manifest,a,old):
    i,s=p["lexeme"],p["source"];q=p["proof"]
    need(s==SID and p["language"]=="es" and p["state"]=="native_slr_concordant_paradigm_upper","source scope")
    need(r is not None and list(r[:4])==p["prior"] and tuple(r[4:6])==("es",p["word"]),"prior identity")
    need(not json.loads(r[-1]).get("conflicts") and p["prior"][1] is None and p["prior"][2] is None,"prior uncertainty")
    need(p["approved_sha256"]==cfg[s]["sha256"]==APP and p["original_sha256"]==RAW and q["denominator"]==DEN and not q["sense_IPM_certified"],"source locks")
    need(q["lexeme"]==i and q["word"]==p["word"] and q["prior_IPM"]==p["prior"][:2] and set(q["head"])=={"en","es"},"head scope")
    need(q["pos"] in {"noun","adj","adv"} and len(q["forms"])==len(set(q["forms"])) and p["word"] in q["forms"] and all(w.isalpha() for w in q["forms"]),"forms")
    allowed={"plural","feminine","masculine","singular","neuter","common-gender"}
    for e,h in q["head"].items():
        need(h["source_sha256"]==PINS[e] and h["artifact"] in ARTIFACTS and h["word"]==p["word"] and h["pos"]==q["pos"] and h["line"]>0 and len(h["raw_sha256"])==64,"head locator")
        fs={h["word"]};tags=set()
        for f in h["forms"]:
            t=set(f.get("tags",[]));w=f["form"]
            if t=={"canonical"} and w==h["word"]:continue
            need(w.isalpha() and t and t<=allowed,"explicit grammatical inflection")
            fs.add(w);tags.update(t)
        need(fs==set(q["forms"]) and (q["pos"]=="adv" and len(fs)==1 or q["pos"]!="adv" and "plural" in tags),"concordant inventory")
        if q["pos"]=="adj" and p["word"].endswith("o"):need("feminine" in tags,"feminine inventory")
    keys={bkey(w) for w in q["forms"]}
    need(set(q["keys"])==keys,"normalization envelope")
    rr=q["raw_rows"];aa=q["approved_rows"]
    need(len({w for w,n in rr})==len(rr) and all(bkey(w) in keys and isinstance(n,int) and n>0 for w,n in rr),"raw row scope")
    need(len({rank for rank,w,v in aa})==len(aa) and all(bkey(w) in keys and math.isfinite(v) and v>=0 for rank,w,v in aa),"approved scope")
    cap=(sum((n*10**12+DEN-1)//DEN for w,n in rr)+sum(math.ceil(v*1e6) for rank,w,v in aa)+len(q["forms"])*((100*10**12+DEN-1)//DEN))/1e6
    need(p["new"]==[p["prior"][0],cap,None] and cap>=p["prior"][0],"conservative upper")
    need(old.execute("select 1 from membership m join binding b on m.id=b.membership_id where m.lexeme_id=? limit 1",(i,)).fetchone(),"bound canonical head")

def approved_check(patch,approved):
    with gzip.open(patch,"rt") as f:rows=[json.loads(line) for line in f]
    jobs={r["lexeme"]:r["proof"] for r in rows}
    extracted=read_approved(approved,jobs)
    for r in rows:
        q=r["proof"];keys=set(q["keys"])
        need(sorted(x for x in extracted if bkey(x[1]) in keys)==q["approved_rows"],"approved full source subset")
    print("Approved SLR21 source and every matching spelling bucket verified")

def run(a):
    if a.approved is not None:approved_check(a.patch,a.approved)
    policy=dict(base=BASE,parent_base="f0fd132354796149ab260bcfb00cfd02920aa0d7c036912eb551e2ac023a041f",parent_hash="5b365753d4a68a302a4efd017342ea391975099d4b296ae47537e17bad23e557",parent_table="stage643_ipm_cutoff_correction",ledger="stage643_ipm_slr_correction",revision="slr-paradigm-envelope-v1",audit=audit,row=row)
    apply(a.base,a.patch,a.audit,a.manifest,a.output,a.receipt,a.parent_receipt,policy)
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("base","patch","audit","manifest","output","receipt"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--parent-receipt",type=Path);p.add_argument("--approved",type=Path)
    run(p.parse_args())
