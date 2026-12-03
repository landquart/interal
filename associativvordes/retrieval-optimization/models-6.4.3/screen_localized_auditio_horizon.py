"""Reopen original Spanish/Italian records for the two most constrained auditio pools."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
import gzip,json,re
from hashlib import sha256
from pathlib import Path
from inventory_model_frequency_scopes import digest,dump,sql,BASE_LOCK,MEMBER_LOCK
from review_frequency_model_frontier import recalc
from replay_raw_ipm_sources import broad,norm

ES="206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1"
IT="075c981ca609a66d62471b9484b612b3269843aa6790806acd4bbb7615811d80"
G={"es":(ES,1019825,"audición"),"it":(IT,805088,"audizione")}
PAT=re.compile(r"(?<!\w)(?:auditio(?:nem|nis)?|audītiō(?:nem|nis)?|audition|audició[nn]|audizion[ei])(?!\w)",re.I)
def scan(l,p):
    pin,c,w=G[l]
    if digest(p)!=pin:raise ValueError("changed pinned dictionary "+l)
    o=defaultdict(list);i=0
    with gzip.open(p,"rb") as f:
        for i,b in enumerate(f,1):
            low=b.lower()
            if all(x not in low for x in (b"audit",b"audiz",b"audic")):continue
            q=json.loads(b)
            if q.get("lang_code")!=l or q.get("pos") not in {"noun","adj","adv","verb"} or not q.get("word"):continue
            raw=q.get("etymology_text") or q.get("etymology_texts") or []
            tx=" ".join(raw) if isinstance(raw,list) else raw
            words=sorted(set(PAT.findall(tx))) if tx else []
            if not words and q["word"]!=w:continue
            slots=[j for j,s in enumerate(q.get("senses",[])) if s.get("glosses") and not s.get("alt_of") and not s.get("form_of")]
            if not slots:continue
            o[q["word"]].append({"locus":[i,sha256(b).hexdigest()],"ordinary_readings":slots,"pos":q["pos"],"terms":words,
                 "cited_formation_text":tx,"global_membership_determined":False})
    if i!=c:raise ValueError("incomplete native edition "+l)
    return o
def go(work,repo,base,member,es,it):
    if (digest(base),digest(member))!=(BASE_LOCK,MEMBER_LOCK):raise ValueError("wrong frozen scope")
    q="et11:element:aud";f="et11:family:aud"
    a=defaultdict(set);p0=defaultdict(set)
    with sql(base) as d,sql(member) as m:
        for l,w in d.execute("SELECT language,word FROM archival_diagnostic WHERE family=?",(f,)):a[l].add(w)
        for l,w in d.execute("SELECT language,word FROM proposal WHERE query=?",(q,)):p0[l].add(w)
        for l,w in m.execute("SELECT language,word FROM added_search_pair WHERE query=?",(q,)):p0[l].add(w)
    floor={}
    for r in map(json.loads,gzip.open(work/"model-frequency-frontier-priorities.jsonl.gz","rt")):
        if r["model"].endswith(":latin-pivot:auditio"):floor[r["language"]]=r["verified_positive_F_floor"]
    cfg={r["id"]:r for r in json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"] if r["language"] in G}
    with ProcessPoolExecutor(max_workers=2) as e:
        xp=e.submit(scan,"es",es);yp=e.submit(scan,"it",it)
        native={"es":xp.result(),"it":yp.result()}
    out=[]
    for l in ("es","it"):
        basewords=set(native[l])|a[l]|{w for w in p0[l] if broad(w).startswith(("audicion","audizion"))}
        mined={broad(w) for w in basewords}
        fc=defaultdict(lambda:defaultdict(list))
        sources=[s for s,x in cfg.items() if x["language"]==l]
        for sid in sources:
            raw=(repo/"frequency lists"/sid).read_bytes()
            if sha256(raw).hexdigest()!=cfg[sid]["sha256"]:raise ValueError("wrong approved frequency data")
            for rank,records in json.loads(raw).items():
                (w,j),=records.items();m=broad(w)
                if m in mined:fc[m][sid].append([rank,w,j])
        for w in sorted(basewords):
            lanes=[];o=[]
            for s in sources:
                hits=fc[broad(w)][s]
                upper=sum(x[2] for x in hits) if hits and all(norm(x[1])==norm(w) for x in hits) else None
                lanes.append(dict(source=s,ipm=[0,upper]));o.append([s,hits])
            F,_=recalc(lanes,cfg)
            out.append(dict(language=l,model=f"stage643:model:aud:{l}:latin-pivot:auditio",
                word=w,current_archive_word=w in a[l],prior_candidate=w in p0[l],
                dictionary_loci=native[l].get(w,[]),approved_frequency_spelling_hits=o,
                spelling_upper_F=F[1],strictly_below_positive_floor=F[1]<floor[l],winner_scope_certified=False,
                new_membership_approved=False))
    r={"original_local_dictionary_rows":{l:v[1] for l,v in G.items()},"candidate_rows":len(out),
       "observed_counts_by_language":{l:dict(Counter("outside_archive" if not x["current_archive_word"] else "archive" for x in out if x["language"]==l)) for l in G},
       "outside_traces":[[x["language"],x["word"],x["spelling_upper_F"]] for x in out if x["dictionary_loci"] and not x["current_archive_word"]],
       "certified_model_count":0,"production_changed":False,
       "output_sha256":dump(work/"localized-auditio-model-horizon.jsonl.gz",out)}
    (work/"localized-auditio-model-horizon-receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","repo","base","member","es","it"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();go(a.work,a.repo,a.base,a.member,a.es,a.it)
