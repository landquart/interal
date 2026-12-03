"""Recover exact cited FR/ES/IT gloss slots by pinned file and recorded line."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
import gzip,json,re
from inventory_model_frequency_scopes import BASE_LOCK,MEMBER_LOCK,sql,digest,dump
from bind_direct_archive_formations import POS,normal

PINS={
 "es":"206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1",
 "fr":"33c7b73bc11d2533c9c0e0be6484ded76bd9ff29337065f2070b4f1b7d2e4f3c",
 "it":"075c981ca609a66d62471b9484b612b3269843aa6790806acd4bbb7615811d80"
}
REF=re.compile(r"\b(es|fr|it)wiktionary@([\da-f]{64}):(\d+)(?:#sense-(\d+))?",re.I)

def collect_source(path,edition,targets):
    if digest(path)!=PINS[edition]:raise ValueError("old local source checksum changed")
    matches={}; maximum=max(targets,default=0)
    with gzip.open(path,"rb") as f:
        for ln,raw in enumerate(f,1):
            if ln>maximum:break
            if ln in targets:matches[ln]=(sha256(raw).hexdigest(),json.loads(raw))
    return matches

def run(work,base,member,original):
    if (digest(base),digest(member))!=(BASE_LOCK,MEMBER_LOCK):raise ValueError("scope sources changed")
    native=gzip.decompress((work/"archive-model-direct-route-audit.jsonl.gz").read_bytes())
    earlier=gzip.decompress((work/"exact-localized-source-locators.jsonl.gz").read_bytes())
    local=json.loads((work/"localized-model-reading-audit-receipt.json").read_text())
    if sha256(earlier).hexdigest()!=local["compact_source_slot_sha256"]:raise ValueError("previous localization changed")
    already={a["scope"] for a in map(json.loads,earlier.splitlines())}
    scoped={x["archive_id"] for x in map(json.loads,native.splitlines()) if x["source_route_state"]=="no_unique_exact_archive_gloss_binding"}
    want=defaultdict(set);records={};t=Counter()
    with sql(base) as d,sql(member) as m:
        against={a:(w,l,p,st,json.loads(doc)) for a,w,l,p,st,doc in m.execute(
             "SELECT id,word,language,pos,archive_status,document_json FROM archive_evidence")}
        for i,f,l,w,lex,sense in d.execute("SELECT id,family,language,word,lexeme_id,sense_id FROM archival_diagnostic"):
            if i not in scoped or i in already:continue
            info=against.get(i.rsplit(":",1)[-1])
            if not info or info[:2]!=(w,l) or info[3]!="confirmed" or not POS.get(info[2].lower()):continue
            meta=info[4];p=POS[info[2].lower()]
            refs=set()
            for key in ("matching_gloss_refs","sources","same_pos_refs"):
                for ed,h,ln,slot in REF.findall(meta.get(key,"") or ""):
                    ed=ed.lower()
                    if h!=PINS[ed]:continue
                    refs.add((ed,int(ln),int(slot)-1 if slot else None))
                    want[ed].add(int(ln))
            records[i]=(f,l,w,lex,sense,p,normal(meta.get("sense") or ""),refs)
    print("old reading line targets", {l:len(x) for l,x in want.items()},flush=True)
    corpus={}
    with ProcessPoolExecutor(max_workers=3) as pool:
        k={l:pool.submit(collect_source,original/(l+"-native.gz"),l,want[l]) for l in PINS}
        for l,f in k.items():corpus[l]=f.result()
    hits=[];out=[]
    for i,(f,l,w,lex,sense,p,gloss,refs) in sorted(records.items()):
        seen=defaultdict(dict)
        for ed,line,slot in sorted(refs,key=lambda y:(y[0],y[1],-1 if y[2] is None else y[2])):
            r=corpus[ed].get(line)
            if not r:continue
            h,ar=r
            if (ar.get("lang_code"),ar.get("word"),ar.get("pos"))!=(l,w,p):continue
            for n,alt in enumerate(ar.get("senses",())):
                if slot is not None and n!=slot or alt.get("form_of") or alt.get("alt_of"):continue
                if not gloss or gloss not in {normal(g) for g in alt.get("glosses",())}:continue
                seen[ed][line,n]=dict(edition=ed,pin=PINS[ed],source_line=line,slot=n,raw_sha256=h,
                   etymology_text=ar.get("etymology_text") or ar.get("etymology_texts") or [],
                   etymology_templates=ar.get("etymology_templates") or [])
        uniquely=[next(iter(k.values())) for k in seen.values() if len(k)==1]
        contested=any(len(k)>1 for k in seen.values())
        state=("one_or_more_exact_cited_romance_source_slots" if uniquely and not contested else
               "multiple_old_gloss_slots_need_exact_source_disambiguation" if contested else
               "no_exact_cited_romance_source_slot")
        t[l,state]+=1
        if state=="one_or_more_exact_cited_romance_source_slots":
            hits.append(dict(scope=i,family=f,language=l,word=w,lexeme=lex,sense=sense,pos=p,readings=uniquely))
        out.append(dict(scope=i,language=l,word=w,condition=state,checked_citations=len(refs)))
    compact=[{**{k:x[k] for k in ("scope","family","language","word","lexeme","sense","pos")},
       "source_loci":[[r["edition"],r["pin"],r["source_line"],r["slot"],r["raw_sha256"]] for r in x["readings"]]} for x in hits]
    r={"input_current_english_gloss_open":len(scoped),"source_scopes_after_previous_localized_cohort":len(records),
       "exact_new_romance_scope_slots":len(hits),"counts":[[l,k,n] for (l,k),n in sorted(t.items())],
       "source_pins":PINS,"compact_scope_sha256":dump(work/"exact-romance-cited-locators.jsonl.gz",compact),
       "all_scope_sha256":dump(work/"romance-cited-reading-census.jsonl.gz",out),
       "detailed_scopes_sha256":dump(work/"romance-cited-reading-evidence.jsonl.gz",hits),
       "membership_or_frequency_changes":0,"production_changed":False}
    (work/"romance-cited-reading-receipt.json").write_text(json.dumps(r,ensure_ascii=False,sort_keys=True,indent=2)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","base","member","original"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.base,a.member,a.original)
