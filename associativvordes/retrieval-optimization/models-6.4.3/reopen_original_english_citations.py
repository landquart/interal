"""Bind current archive scope to its original exact English-edition reference."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import gzip,json,re
from inventory_model_frequency_scopes import BASE_LOCK,MEMBER_LOCK,digest,dump,sql
from bind_direct_archive_formations import POS,normal
from fetch_pinned_original_en_snapshot import EXPECTED

REF=re.compile(r"\benwiktionary@([\da-f]{64}):(\d+)(?:#sense-(\d+))?",re.I)
def from_archive(p,targets):
    if digest(p)!=EXPECTED:raise ValueError("public archive does not match originally cited English snapshot")
    wanted=defaultdict(list)
    last=max(targets)
    with gzip.open(p,"rb") as fh:
        for i,b in enumerate(fh,1):
            if i in targets:wanted[i]=[sha256(b).hexdigest(),json.loads(b)]
            if i>=last:break
    return wanted

def run(work,base,member,edition):
    if (digest(base),digest(member))!=(BASE_LOCK,MEMBER_LOCK):raise ValueError("stage sources changed")
    old=gzip.decompress((work/"archive-model-direct-route-audit.jsonl.gz").read_bytes())
    pending={p["archive_id"] for p in map(json.loads,old.splitlines()) if p["source_route_state"]=="no_unique_exact_archive_gloss_binding"}
    recovered={a["scope"] for name in ("exact-romance-cited-locators.jsonl.gz","exact-localized-source-locators.jsonl.gz")
                  for a in map(json.loads,gzip.decompress((work/name).read_bytes()).splitlines())}
    lookups={};wanted=set()
    with sql(base) as d,sql(member) as m:
        metadata={i:(w,l,p,s,json.loads(b)) for i,w,l,p,s,b in m.execute("SELECT id,word,language,pos,archive_status,document_json FROM archive_evidence")}
        for i,f,w,l,x,s in d.execute("SELECT id,family,word,language,lexeme_id,sense_id FROM archival_diagnostic"):
            if i not in pending or i in recovered:continue
            info=metadata.get(i.rsplit(":",1)[-1])
            if not info or info[:2]!=(w,l) or info[3]!="confirmed" or not POS.get(info[2].lower()):continue
            p=POS[info[2].lower()];doc=info[4];r=set()
            for k in ("matching_gloss_refs","sources","same_pos_refs"):
                for h,line,slot in REF.findall(doc.get(k,"") or ""):
                    if h==EXPECTED:r.add((int(line),int(slot)-1 if slot else None))
            wanted.update(j for j,_ in r)
            lookups[i]=(f,l,w,x,s,p,normal(doc.get("sense") or ""),r)
    print("original English line targets",len(lookups),len(wanted),max(wanted,default=0),flush=True)
    originals=from_archive(edition,wanted)
    out=[]; compact=[];counts=Counter()
    for i,(f,l,w,x,s,p,g,locs) in sorted(lookups.items()):
        matched={}
        for j,pos in sorted(locs,key=lambda t:(t[0],-1 if t[1] is None else t[1])):
            if j not in originals:continue
            h,a=originals[j]
            if (a.get("lang_code"),a.get("word"),a.get("pos"))!=(l,w,p):continue
            for n,q in enumerate(a.get("senses",[])):
                if pos is not None and n!=pos or q.get("alt_of") or q.get("form_of"):continue
                if not g or g not in {normal(z) for z in q.get("glosses",[])}:continue
                matched[j,n]=dict(edition="en",pin=EXPECTED,source_line=j,slot=n,raw_sha256=h,
                      etymology_text=a.get("etymology_text") or a.get("etymology_texts") or [],
                      etymology_templates=a.get("etymology_templates") or [])
        cond="exact_original_english_scope" if len(matched)==1 else "unresolved_original_scope"
        counts[l,cond]+=1
        if len(matched)!=1:continue
        a,=matched.values()
        out.append(dict(scope=i,family=f,language=l,word=w,lexeme=x,sense=s,pos=p,readings=[a]))
        compact.append(dict(scope=i,family=f,language=l,word=w,source_locus=[EXPECTED,a["source_line"],a["slot"],a["raw_sha256"]]))
    r=dict(original_raw_sha256=EXPECTED,inspected_unbound_scopes=len(lookups),original_english_citations=len(wanted),
           exact_original_english_scopes=len(compact),by_language=[[l,s,n] for (l,s),n in sorted(counts.items())],
           exact_compact_loci_sha256=dump(work/"exact-original-english-source-loci.jsonl.gz",compact),
           exact_detailed_sha256=dump(work/"exact-original-english-source-readings.jsonl.gz",out),
           frequency_transferred=False,new_memberships=0,production_changed=False)
    (work/"original-english-source-readings-receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
    print(r,flush=True)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","base","member","edition"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.base,a.member,a.edition)
