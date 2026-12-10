#!/usr/bin/env python3
"""Source-locked ruWaC remaining recorded native-lemma envelope replay.

Scope: recorded spelling only, not a lemma alias census or sense count.
Reconstruct the entire approved list before generating any patch.
"""
import argparse, collections, gzip, json, lzma, re, sqlite3, sys, unicodedata
from decimal import Decimal as D, ROUND_HALF_UP, ROUND_CEILING
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from apply_bounds import J,need,sha,apply,logical_hash,RANKS

SID="ru/ruwac.out.gz.lpos-clean2-biwt.cleaned_recommended_min100_ipm6.json"
RAW="200dbeafc12475392cd45f372e487865743cc6ab1fe0874c36b2afb67ab2a3f6"
APP="3ef3d1d8240c41dd970bc0bbbad4783cfcc29d3ac37ca223223d7418ce988369"
D176="a0d155e2b9f835c574dd6c38e7a4c4fc815c837c7becea3938179211aa923552"
D177="786a0c9a082593093cb478b9c3a2794047fffcd0c168848e5e2b7cfadcc6f83d"
PARENT_LOCKS={
    "d176":(D176,"stage643_exact_owner_audited_archive_roster_d176"),
    "d177":(D177,"stage643_exact_protected_archive_roster_d177"),
}
HIST="d130-exact-dewac-and-ruwac-replays-20261209/ruwac-receipt.json"
DEN=1464816263
ROWS=493246
MASS=1581955656
TAGS=set("acimnpqrsv")
PAT=re.compile(r"[а-яё]+(?:-[а-яё]+)*\Z")
SIMPLE=re.compile(r"[а-яё]+\Z")
REV="native-ruwac-recorded-lemma-envelope-v1"
LEDGER="stage643_ipm_ruwac_native_envelope"

def normal(w):
    return w.lower().strip().replace("\xad","")

def broad(w):
    return "".join(c for c in unicodedata.normalize("NFKC",w.casefold()) if c.isalpha()).replace("ё","е")

def upper(n):
    return float((D(n)*1000000/D(DEN)).quantize(D(".000001"),rounding=ROUND_CEILING))

def ro(p):
    return sqlite3.connect(p.resolve().as_uri()+"?mode=ro&immutable=1",uri=True)

def source_scan(raw,approved,wanted):
    need(sha(raw)==RAW and sha(approved)==APP,"source identity")
    counts=collections.Counter()
    bytag=collections.Counter()
    hits=collections.defaultdict(list)
    n=mass=0
    with lzma.open(raw,"rt",encoding="utf-8") as f:
        for n,line in enumerate(f,1):
            label,k,*_=line.rstrip("\r\n").split("\t")
            q=int(k)
            need(q>=0,"negative count")
            mass+=q
            w,sep,t=label.lower().rpartition("_")
            w=normal(w)
            if sep and t in TAGS and PAT.fullmatch(w):
                counts[w]+=q
                bytag[t]+=1
            # Include every native POS row in the broad spelling bucket,
            # including tags that the historical producer excluded.
            if sep and broad(w) in wanted:
                hits[broad(w)].append([n,label,q])
    need((n,mass)==(ROWS,MASS),"source census")
    retained=sorted(((w,n) for w,n in counts.items() if n>=100),key=lambda x:(-x[1],x[0]))
    need(len(retained)==162487 and sum(n for w,n in retained)==DEN,"approved denominator")
    need(len(counts)==358070 and sum(counts.values())==1474385835,"all native lemma census")
    def ipm(n):
        return (D(n)*1000000/D(DEN)).quantize(D(".000001"),rounding=ROUND_HALF_UP)
    rebuilt=("{\n"+",\n".join(f'  "{i}": {{\n    {json.dumps(w,ensure_ascii=False)}: {ipm(n):.6f}\n  }}' for i,(w,n) in enumerate(retained,1))+"\n}\n").encode()
    need(rebuilt==approved.read_bytes(),"approved byte parity")
    return counts,hits,dict(raw_rows=n,raw_total=mass,approved_rows=len(retained),denominator=DEN,kept_tag_rows=dict(bytag),approved_byte_parity=True)

def candidates(db):
    result=[]
    rejects=collections.Counter()
    for i,w,lo,hi,pt,st,ev,ob in db.execute("""SELECT a.lexeme_id,a.word,a.ipm_lower,a.ipm_upper,a.lexical_point_ipm,a.state,a.evidence,b.payload
        FROM ipm_lexeme_source a LEFT JOIN stage643_ipm_rescan b USING(lexeme_id,source_id)
        WHERE a.source_id=? AND a.ipm_upper IS NULL ORDER BY a.lexeme_id""",(SID,)):
        if pt is not None or not SIMPLE.fullmatch(normal(w)):
            rejects["ineligible_spelling_or_point"]+=1
            continue
        if json.loads(ev).get("conflicts") or ob is None:
            rejects["conflict_or_missing_rescan"]+=1
            continue
        o=json.loads(ob)
        if o.get("state")!="truncated_absent" or o.get("exact_rows") or o.get("variant_rows") or o.get("source_sha256")!=APP:
            rejects["not_verified_truncated_absence"]+=1
            continue
        result.append((i,w,lo,st))
    return result,rejects

def proof_rows(candidates,counts,hits):
    patch=[]
    rejected=collections.Counter()
    for i,w,lo,st in candidates:
        exact=counts[normal(w)]
        rows=hits[broad(w)]
        if exact>=100:
            rejected["native_exact_bucket_not_truncated"]+=1
            continue
        n=max(99,sum(r[2] for r in rows))
        hi=upper(n)
        if lo>hi:
            rejected["prior_lower_exceeds_envelope"]+=1
            continue
        patch.append(dict(lexeme=i,source=SID,language="ru",word=w,prior=[lo,None,None,st],new=[lo,hi,None],
            state=REV,approved_sha256=APP,original_sha256=RAW,revision=REV,
            proof=dict(denominator=DEN,count=n,exact_normalized_count=exact,raw_rows=rows,
            scope="native recorded spelling envelope, all matching POS rows; no unverified aliases or sense allocation",
            sense_IPM_certified=False)))
    return patch,rejected

def run(a):
    parent=json.loads(a.parent.read_text())
    expected,ledger=PARENT_LOCKS[a.parent_kind]
    need(parent["physical_sha256"]==sha(a.base) and parent["logical_sha256"]==expected,"physical parent lock")
    manifest=json.loads(a.manifest.read_text())
    need(manifest[SID]["sha256"]==RAW and manifest[SID]["adapted_sha256"]==APP,"manifest identity")
    historical=a.manifest.parent.parent/HIST
    hist=json.loads(historical.read_text())
    need(hist["original_sha256"]==RAW and hist["approved_source_sha256"]==APP and hist["raw_count"]==ROWS and hist["raw_frequency"]==MASS and hist["replays"]["recommended_min100"]["byte_parity"] and hist["replays"]["recommended_min100"]["denominator"]==DEN,"historical native receipt")
    with ro(a.base) as db:
        need(logical_hash(db,{"stage643_current_recorded_pool",*RANKS,ledger})==expected,"logical parent lock")
        need(db.execute("SELECT sha256 FROM ipm_source WHERE id=?",(SID,)).fetchall()==[(APP,)],"database source lock")
        cs,rej=candidates(db)
        before=db.execute("SELECT count(*) FROM ipm_lexeme_source WHERE ipm_upper IS NULL").fetchone()[0]
        before_ru=db.execute("SELECT count(*) FROM ipm_lexeme_source WHERE source_id=? AND ipm_upper IS NULL",(SID,)).fetchone()[0]
    counts,hits,scan=source_scan(a.raw,a.approved,{broad(w) for i,w,lo,st in cs})
    patch,rej2=proof_rows(cs,counts,hits)
    rej.update(rej2)
    a.out.mkdir(parents=True,exist_ok=True)
    p=a.out/"bounds.jsonl.gz"
    with p.open("wb") as f,gzip.GzipFile(fileobj=f,mode="wb",mtime=0,filename="") as g:
        for row in patch:
            g.write((J(row)+"\n").encode())
    audit=dict(base_sha256=sha(a.base),source_manifest_sha256=sha(a.manifest),correction_sha256=sha(p),
        corrections=len(patch),sources={SID:dict(scan,changed=len(patch),historical_receipt_sha256=sha(historical))},
        previous_unknown=before,previous_ruwac_unknown=before_ru,rejected=dict(rej))
    ap=a.out/"source-audit.json"
    ap.write_text(J(audit)+"\n")
    print(J(audit),flush=True)
    need(before_ru==len(patch)+sum(rej.values()),"unaccounted Russian source pairs")
    if not patch:
        return
    expected={(x["lexeme"],x["source"]):x for x in patch}
    def auditcheck(x,m,mp):
        need(x==audit and m[SID]["sha256"]==RAW and m[SID]["adapted_sha256"]==APP and sha(a.raw)==RAW and sha(a.approved)==APP,"audit/source lock")
    def rowcheck(x,r,cfg,m,au,db):
        need(x==expected[(x["lexeme"],x["source"])],"proof payload drift")
        need(r is not None and list(r[:4])==x["prior"] and tuple(r[4:6])==("ru",x["word"]) and cfg[SID]["sha256"]==APP,"row/source scope")
        need(not json.loads(r[-1]).get("conflicts"),"scope conflict")
        o=json.loads(db.execute("SELECT payload FROM stage643_ipm_rescan WHERE lexeme_id=? AND source_id=?",(x["lexeme"],SID)).fetchone()[0])
        need(o.get("state")=="truncated_absent" and not o.get("exact_rows") and not o.get("variant_rows") and o.get("source_sha256")==APP,"rescan scope")
        q=x["proof"]
        need(q["raw_rows"]==hits[broad(x["word"])] and q["exact_normalized_count"]==counts[normal(x["word"])]<100 and q["count"]==max(99,sum(v[2] for v in q["raw_rows"])) and x["new"]==[x["prior"][0],upper(q["count"]),None],"native envelope arithmetic")
    policy=dict(base=sha(a.base),ledger=LEDGER,revision=REV,audit=auditcheck,row=rowcheck)
    out=a.out/"corrected.sqlite"
    receipt=apply(a.base,p,ap,a.manifest,out,a.out/"integration-receipt.json",policy=policy)
    need(receipt["unknown_upper"]==before-len(patch),"unaccounted unknown intervals")
    need(all(x["prior_strict_not_reproduced"]==0 and x["documented_winner_changed_or_lost"]==0 for x in receipt["rank_status"].values()),"narrowing invalidated previous choices")
    with ro(out) as db:
        need(db.execute("SELECT count(*) FROM ipm_lexeme_source WHERE source_id=? AND ipm_upper IS NULL",(SID,)).fetchone()[0]==before_ru-len(patch),"remaining source census")
    # Keep compact evidence and receipt; the parent and source are replayable.
    if not a.keep_database:
        if not a.keep_database:out.unlink()

def selftest():
    assert broad("СЁМ-ГА")==broad("семга")
    assert normal(" СЛО\u00adВО ")=="слово"
    assert upper(99)>=99*1000000/DEN
    cs=[("x","слово",0,"unknown_upper"),("y","слова",0,"unknown_upper"),("z","нечто",1,"unknown_upper")]
    c=collections.Counter({"слово":30,"слова":100})
    h=collections.defaultdict(list,{"слово":[[1,"слово_n",30],[2,"слово_v",80]]})
    p,r=proof_rows(cs,c,h)
    assert len(p)==1 and p[0]["proof"]["count"]==110 and p[0]["new"]==[0,upper(110),None]
    assert r=={"native_exact_bucket_not_truncated":1,"prior_lower_exceeds_envelope":1}

if __name__=="__main__":
    selftest()
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("base","parent","raw","approved","manifest","out"):
        p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--parent-kind",choices=tuple(PARENT_LOCKS),default="d176")
    p.add_argument("--keep-database",action="store_true")
    p.add_argument("--keep-database",action="store_true")
    run(p.parse_args())
