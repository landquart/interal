"""Reproduce the whole-stem Russian subtitle cap for the exact CIV noun."""
import argparse
import collections
import gzip
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import sys
import unicodedata
from decimal import ROUND_CEILING
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from apply_bounds import J,need,sha,apply,logical_hash,RANKS,count_ipm,quant,recalc

SID="ru/hermit_2018_ru_full_lemmatized_pymorphy3_ipm6.json"
RNC="ru/rnc-orig.out.lpos-clean2-biwt.cleaned_ipm6.json"
RAW="32dfd94138aea2667ec455dcc8512029e39bd4b8ea70b09410d569b69d511a30"
APP="2a63796590a682ec3effa86f8e56b811253fa1a907a4e01fa3796337ebd67733"
PARENT="b9ca47136baaf6f02d0503a7cf7c5bc886caf5150add68bb5a10b80d01d32ebd"
TARGET="s642:lexeme:26b885109988ab6a6020ed4cd70188ac884dcb2fee5931470035ed9b0d707a95"
OWNER_HASH="fa576e9818164ec9c171f117eb44d6247bc6e78d88939f8691b7cfd36eda2d1e"
MODEL="stage643:model:civ:ru:latin-pivot:civilis"
WIN="et11:lexeme:2713"
WORD="цивильное"
DEN=152944432
REV="d179-hermit-ru-civil-whole-stem"
TABLES={"ipm_lexeme","ipm_lexeme_source","binding","stage643_frequency_replay","stage643_membership_ipm",
        "direct_preferred_model","stage643_current_recorded_pool",*RANKS,"stage643_ipm_ruwac_native_envelope"}
PAT=re.compile("ц[иы]вил[ьъ]?н")

def key(w):
    return "".join(ch for ch in unicodedata.normalize("NFKC",w.casefold()) if ch.isalpha())

def scan(raw):
    need(sha(raw)==RAW,"historical raw source lock")
    rows=[]; normalized=collections.Counter();den=0
    with raw.open(encoding="utf-8") as f:
        for i,row in enumerate(f,1):
            w,n=row.strip().rsplit(maxsplit=1);n=int(n)
            need(n>=0,"negative historical count")
            a=w.lower().strip()
            if a.isalpha() and len(a)<=45:
                den+=n
            if PAT.search(key(w)):
                rows.append([i,w,n])
                normalized[a]+=n
    need((i,den)==(1423050,DEN),"historical raw census or denominator")
    n=sum(normalized.values())
    # Summing outward-rounded IPM by historical wordform also bounds their
    # per-wordform quantized sum. Include filtered tokens and other POS.
    upper=max(quant(count_ipm(n,DEN),ROUND_CEILING),
              round(sum(quant(count_ipm(v,DEN),ROUND_CEILING) for v in normalized.values()),6))
    need(n>0 and upper>0 and any(x[1]==WORD for x in rows),"positive exact-token evidence")
    return rows,n,upper

def ro(path):
    return sqlite3.connect(path.resolve().as_uri()+"?mode=ro&immutable=1",uri=True)

def validate_identity(c):
    q=c.execute("SELECT id,sense_id,payload FROM membership WHERE lexeme_id=?",(TARGET,)).fetchall()
    need(len(q)==1,"one exact accepted scope")
    scope,sense,raw=q[0]
    need(hashlib.sha256(raw.encode()).hexdigest()==OWNER_HASH,"scope decision changed")
    m=json.loads(raw)
    i=m["source"]["intake_identity"];p=m["source"]["published_binding"]
    need(i["pos"]=="noun" and i["word"]==WORD and i["source_aliases"]==[] and i["sense_id"]==sense
         and m["documented_model"]==MODEL and p["parent_word"]=="цивильный" and p["method"]=="native_derivation"
         and p["source_reading"]=="гражданская одежда в отличие от формы силовых структур","unsupported stem closure")
    need(c.execute("SELECT model_id FROM binding WHERE membership_id=?",(scope,)).fetchall()==[(MODEL,)],"binding scope")
    return scope,sense

def run(a):
    parent=json.loads(a.parent.read_text())
    need(parent["output_sha256"]==sha(a.base) and parent["logical_delta_sha256"]==PARENT,"parent build receipt")
    need(sha(a.approved)==APP,"approved lemma source lock")
    manifest=json.loads(a.manifest.read_text())
    need(manifest[SID]["sha256"]==RAW and manifest[SID]["adapted_sha256"]==APP,"source manifest")
    raw,n,upper=scan(a.raw)
    with ro(a.base) as c:
        need(logical_hash(c,TABLES)==PARENT,"parent logical lock")
        scope,sense=validate_identity(c)
        prior=c.execute("SELECT ipm_lower,ipm_upper,lexical_point_ipm,state FROM ipm_lexeme_source WHERE lexeme_id=? AND source_id=?",(TARGET,SID)).fetchall()
        need(prior==[(0.0,None,None,"unknown_upper")],"existing source scope changed")
        cfg={s:{"category":cat} for s,cat in c.execute("SELECT id,category FROM ipm_source WHERE language='ru' AND available=1")}
        ipm={s:[lo,hi] for s,lo,hi in c.execute("SELECT source_id,ipm_lower,ipm_upper FROM ipm_lexeme_source WHERE lexeme_id=?",(TARGET,))}
        need(ipm[RNC][1] is None,"keep normative source unresolved")
        prospective=dict(ipm);prospective[SID]=[0.0,upper]
        F,_=recalc(cfg,prospective)
        for t in RANKS:
            p=json.loads(c.execute(f"SELECT payload FROM {t} WHERE model=?",(MODEL,)).fetchone()[0])
            r=json.loads(c.execute("SELECT payload FROM stage643_current_recorded_pool WHERE model=? AND rank_table=?",(MODEL,t)).fetchone()[0])
            d={z["lexeme"]:z["F"] for z in p["documented_candidates"]}
            need(not p["new_or_changed_model_competitor_coverage_requires_recheck"] and not r["recorded_competitors"]
                 and p["documented_representative"] is None and d[TARGET][1]>=d[WIN][0]
                 and max([F[1]]+[v[1] for l,v in d.items() if l not in (WIN,TARGET)])<d[WIN][0],"not an exact strict improvement")
    proof=dict(denominator=DEN,raw_rows=raw,count=n,source_IPM_upper=upper,scope=scope,sense=sense,parent_word="цивильный",
               envelope="whole frozen normalised stem, includes related words and other POS, no alias or meaning assignment",
               prospective_F=F,normative_source_stays_unknown=True,sense_IPM_certified=False)
    item=dict(lexeme=TARGET,source=SID,language="ru",word=WORD,prior=list(prior[0]),new=[0.0,upper,None],
              state=REV,approved_sha256=APP,original_sha256=RAW,revision=REV,proof=proof)
    a.out.mkdir(parents=True,exist_ok=True)
    p=a.out/"bounds.jsonl.gz"
    with p.open("wb") as stream,gzip.GzipFile(fileobj=stream,mode="wb",mtime=0,filename="") as g:
        g.write((J(item)+"\n").encode())
    audit=dict(base_sha256=sha(a.base),corrections=1,sources={SID:{"changed":1}},source_sha256=RAW,source_manifest_sha256=sha(a.manifest),approved_sha256=APP,correction_sha256=sha(p),proof=proof)
    ap=a.out/"source-audit.json";ap.write_text(J(audit)+"\n")
    def auditcheck(x,m,mp):
        need(x==audit and m[SID]==manifest[SID] and mp==a.manifest and sha(a.raw)==RAW and sha(a.approved)==APP,"replay source mismatch")
    def rowcheck(x,r,cfg,m,au,db):
        need(x==item and list(r[:4])==item["prior"] and tuple(r[4:6])==("ru",WORD) and cfg[SID]["sha256"]==APP,
             "source row drift")
        need(validate_identity(db)==(scope,sense),"scope drift")
    policy=dict(base=sha(a.base),ledger="stage643_ipm_hermit_ru_civil_d179",revision=REV,audit=auditcheck,row=rowcheck)
    out=a.out/"corrected.sqlite"
    rr=apply(a.base,p,ap,a.manifest,out,a.out/"integration-receipt.json",policy=policy)
    need(rr["unknown_upper"]==3125 and rr["corrected_pairs"]==1 and
         all(r["unique_in_documented_and_current_recorded_pool"]==1825 and r["new_strict_recorded_winner"]==1
             and r["prior_strict_not_reproduced"]==0 and r["documented_winner_changed_or_lost"]==0
             for r in rr["rank_status"].values()),"rank/audit census")
    with ro(out) as c:
        for t in RANKS:
            z=json.loads(c.execute(f"SELECT payload FROM {t} WHERE model=?",(MODEL,)).fetchone()[0])
            need(z["strict_representative_within_documented_and_recorded_residual_pool"]==WIN,"unexpected winner")
    if not a.keep_database:out.unlink()

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("base","parent","raw","approved","manifest","out"):
        p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--keep-database",action="store_true")
    run(p.parse_args())
