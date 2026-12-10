"""One recorded-scope subtitle envelope pass, with explicit morphology and authority locks."""
import argparse,collections,gzip,hashlib,json,re,sys
from pathlib import Path
from decimal import ROUND_CEILING
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"d179-hermit-ru-civil"))
from replay import RAW,APP,SID,RNC,DEN,J,need,sha,apply,logical_hash,RANKS,count_ipm,quant,recalc,key,ro,TABLES as CIV_TABLES

PARENT="b0d49df95c89cd00a8f44e668d43458f000f13f1e976226245797c7251bf2e30"
TABLES=(CIV_TABLES-{"stage643_ipm_ruwac_native_envelope"})|{"stage643_ipm_hermit_ru_civil_d179"}
REV="d180-hermit-ru-stem-bounds"
SPECS=[
 ("финитный","et11:lexeme:4271","fin:ru:latin-pivot:finire","финит[а-яё]*н",None,
  "Full adjectival forms retain финитн; the epenthetic short form финитен is included. Also includes the other recorded compounds.",
  ["24277de0d4eb0593f5f04ab521d757c9204833100bcddcad1194b75dd6bb2348"]),
 ("фундаменталка","s642:lexeme:b829cc7da3f75af0b055090d98a3d0fc790649dcbc0d34d261791811af73d574","fund:ru:latin-pivot:fundamentum","фундаментал","фундаментальный",
  "Both archived lexical meanings use the same stem; the envelope includes parent adjective and related spellings, including plural short-genitive forms.",
  ["a57d32ddc81047e1e9f0f472598db040b1886ae302cdb183f81286d1dbe9b1a1","3109971e308c9e6dbf0887abb9cdd64cf92bf6045328cedc9a68a98e095ff5ef"]),
 ("экспортёрский","s642:lexeme:43e699bd37f026e3f73255d4e39727e6a9a3d5db54e9d1d77740ad0e6a87aaf4","port:ru:prefix:out:ex","экспорт[её]р","экспортёр",
  "The inherited stem is present in all recorded adjective forms; include both ё and е, the parent noun, and compounds.",
  ["972729e73da736db738be9d5a384876534b840030b1a4a9e65573cfaf16c0632"]),
]
PINS={s[1]:s for s in SPECS}

def positions(c,s):
    w,i,m,pat,donor,explanation,hashes=s;m="stage643:model:"+m
    out=[]
    rows=c.execute("SELECT id,sense_id,payload FROM membership WHERE lexeme_id=? ORDER BY id",(i,)).fetchall()
    need([hashlib.sha256(r[2].encode()).hexdigest() for r in rows]==hashes,"scope payload lock")
    for sc,se,r in rows:
        a=json.loads(r)
        need(a["scope"]==sc and a["sense"]==se and a["lexeme"]==i and a["documented_model"]==m
             and c.execute("SELECT model_id FROM binding WHERE membership_id=?",(sc,)).fetchall()==[(m,)],"scope binding lock")
        if donor:
            z=a["source"];p=z["published_binding"];x=z["intake_identity"]
            need(p["word"]==w and p["parent_word"]==donor and x["source_aliases"]==[],"unclosed native inflection")
        else:
            need(a["gloss"]=="матем. конечный, ограниченный чем-либо, связанный с конечным числом"
                 and a["language"]=="ru","exact historical adjective")
        out.append([sc,se])
    return out

def run(a):
    parent=json.loads(a.parent.read_text())
    need(parent["output_sha256"]==sha(a.base) and parent["logical_delta_sha256"]==PARENT,"parent build receipt")
    need(sha(a.raw)==RAW and sha(a.approved)==APP,"independent source verification")
    manifest=json.loads(a.manifest.read_text())
    need(manifest[SID]["sha256"]==RAW and manifest[SID]["adapted_sha256"]==APP,"source manifest identity")
    patterns=[(s[1],re.compile(s[3])) for s in SPECS]
    obs=collections.defaultdict(list);den=0
    with a.raw.open(encoding="utf-8") as f:
        for index,row in enumerate(f,1):
            w,n=row.strip().rsplit(maxsplit=1);n=int(n)
            need(n>=0,"native count")
            q=w.lower().strip()
            if q.isalpha() and len(q)<=45:den+=n
            k=key(w)
            for i,r in patterns:
                if r.search(k):obs[i].append([index,w,n])
    need((index,den)==(1423050,DEN),"original corpus denominator")
    items=[];targets={}
    with ro(a.base) as c:
        need(logical_hash(c,TABLES)==PARENT,"parent logical lock")
        cfg={sid:{"category":cat} for sid,cat in c.execute("SELECT id,category FROM ipm_source WHERE language='ru' AND available=1")}
        for s in SPECS:
            w,i,m,pat,donor,explanation,h=s;m="stage643:model:"+m
            scoped=positions(c,s)
            prior=c.execute("SELECT ipm_lower,ipm_upper,lexical_point_ipm,state FROM ipm_lexeme_source WHERE lexeme_id=? AND source_id=?",(i,SID)).fetchall()
            need(prior==[(0.0,None,None,"unknown_upper")],"frequency prior drift")
            counts=collections.Counter()
            for _,x,v in obs[i]:counts[x.lower().strip()]+=v
            n=sum(counts.values())
            need(n>0,"not a positive evidence envelope")
            upper=max(quant(count_ipm(n,DEN),ROUND_CEILING),round(sum(quant(count_ipm(v,DEN),ROUND_CEILING) for v in counts.values()),6))
            ips={sid:[lo,hi] for sid,lo,hi in c.execute("SELECT source_id,ipm_lower,ipm_upper FROM ipm_lexeme_source WHERE lexeme_id=?",(i,))}
            need(ips[RNC][1] is None,"old normative source remains unknown")
            ips[SID]=[0.0,upper]
            F,_=recalc(cfg,ips)
            for t in RANKS:
                rank=json.loads(c.execute(f"SELECT payload FROM {t} WHERE model=?",(m,)).fetchone()[0])
                pool=json.loads(c.execute("SELECT payload FROM stage643_current_recorded_pool WHERE model=? AND rank_table=?",(m,t)).fetchone()[0])
                ds={z["lexeme"]:z["F"] for z in rank["documented_candidates"]}
                win=max(ds,key=lambda l:ds[l][0])
                need(not rank["new_or_changed_model_competitor_coverage_requires_recheck"]
                     and not pool["recorded_competitors"] and rank["documented_representative"] is None
                     and i!=win and ds[i][1]>=ds[win][0]
                     and max([F[1]]+[v[1] for l,v in ds.items() if l not in (win,i)])<ds[win][0],
                     "not an exact strict improvement")
                targets[t,m]=win
            proof=dict(denominator=DEN,raw_rows=obs[i],count=n,source_IPM_upper=upper,exact_scopes=scoped,
                       pattern=pat,stem_closure=explanation,prospective_F=F,normative_source_stays_unknown=True,
                       sense_IPM_certified=False)
            items.append(dict(lexeme=i,source=SID,language="ru",word=w,prior=list(prior[0]),new=[0.0,upper,None],
                              state=REV,approved_sha256=APP,original_sha256=RAW,revision=REV,proof=proof))
    a.out.mkdir(parents=True,exist_ok=True)
    p=a.out/"bounds.jsonl.gz"
    with p.open("wb") as stream,gzip.GzipFile(fileobj=stream,mode="wb",mtime=0,filename="") as g:
        for i in items:g.write((J(i)+"\n").encode())
    audit=dict(base_sha256=sha(a.base),corrections=len(items),sources={SID:{"changed":len(items)}},
               source_sha256=RAW,source_manifest_sha256=sha(a.manifest),approved_sha256=APP,correction_sha256=sha(p),
               models=[dict(rank_table=t,model=m,winner=w) for (t,m),w in sorted(targets.items())])
    ap=a.out/"source-audit.json";ap.write_text(J(audit)+"\n")
    expected={z["lexeme"]:z for z in items}
    def auditcheck(x,m,mp):
        need(x==audit and m[SID]==manifest[SID] and mp==a.manifest and sha(a.raw)==RAW and sha(a.approved)==APP,"source mismatch")
    def rowcheck(x,r,cfg,m,au,db):
        need(x==expected[x["lexeme"]] and list(r[:4])==x["prior"] and tuple(r[4:6])==("ru",x["word"])
             and cfg[SID]["sha256"]==APP and positions(db,PINS[x["lexeme"]])==x["proof"]["exact_scopes"],"row or scope drift")
    policy=dict(base=sha(a.base),ledger="stage643_ipm_hermit_ru_stems_d180",revision=REV,audit=auditcheck,row=rowcheck)
    out=a.out/"corrected.sqlite"
    rr=apply(a.base,p,ap,a.manifest,out,a.out/"integration-receipt.json",policy=policy)
    need(rr["unknown_upper"]==3122 and rr["corrected_pairs"]==3 and
         all(r["unique_in_documented_and_current_recorded_pool"]==1828 and r["new_strict_recorded_winner"]==3
             and r["prior_strict_not_reproduced"]==0 and r["documented_winner_changed_or_lost"]==0
             for r in rr["rank_status"].values()),"rank/audit census")
    with ro(out) as c:
        for (t,m),w in targets.items():
            z=json.loads(c.execute(f"SELECT payload FROM {t} WHERE model=?",(m,)).fetchone()[0])
            need(z["strict_representative_within_documented_and_recorded_residual_pool"]==w,"unexpected winner")
    if not a.keep_database:
        out.unlink()

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("base","parent","raw","approved","manifest","out"):
        p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--keep-database",action="store_true")
    run(p.parse_args())
