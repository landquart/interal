"""Reopen archived exact lexical readings in the originally cited local editions.

Do not infer identity from same heading, POS, URL, or translated synonym alone.
Keep pinned original references separate from a newer dictionary's same title.
"""
from argparse import ArgumentParser
from collections import Counter,defaultdict
import gzip,json
from hashlib import sha256
from pathlib import Path
import re
from inventory_model_frequency_scopes import BASE_LOCK,MEMBER_LOCK,digest,dump,sql
from bind_direct_archive_formations import POS,normal

ED={
 "ru":("5748a65ca398abd3f09c2c0dd84767b17e9288c44b26b58e5a32aaa41fc80645",
       "98bebfb8013064d23bc6f0981b64cd097f64e098c9e434ebb97684c9606cc2da"),
 "de":("e6cc10f5b91b8048d85851ae8010c8df3e8efaa4366302164bd4cfbc3621ad57",
       "3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe")
}
LOCATOR=re.compile(r"\b(ru|de)wiktionary@([\da-f]{64}):(\d+)(?:#sense-(\d+))?",re.I)
def cited(meta):
    loc=defaultdict(set)
    for k in ("matching_gloss_refs","same_pos_refs","sources"):
        for ed,h,line,s in LOCATOR.findall(meta.get(k,"") or ""):
            ed=ed.lower()
            if h!=ED[ed][1]:continue
            if s:loc[ed].add((int(line),int(s)-1))
            else:loc[ed].add((int(line),None))
    return loc

def single_matches(rows,gloss):
    return [x for x in rows if gloss and gloss in {normal(q) for q in x["glosses"]}]

def read_edition(path,name,targets):
    p,source=ED[name]
    if digest(path)!=p:raise ValueError("localized edition database bytes changed")
    db=sql(path)
    r,=db.execute("SELECT identity FROM checkpoint WHERE id=1").fetchone()
    if json.loads(r)["archive"]!=source:raise ValueError("edition checkpoint differs")
    rows=defaultdict(list)
    for language,word,pos,ln,doc,h in db.execute(
          "SELECT language,word,pos,line,payload,raw_sha256 FROM article"):
        key=(language,word,pos)
        if key not in targets:continue
        ar=json.loads(doc)
        for i,s in enumerate(ar.get("senses",())):
            if not s.get("glosses") or s.get("form_of") or s.get("alt_of"):continue
            rows[key].append(dict(edition=name,archive_sha256=source,line=ln,record_sha256=h,slot=i,
                glosses=s["glosses"],etymology_text=ar.get("etymology_text") or ar.get("etymology_texts") or [],
                etymology_templates=ar.get("etymology_templates") or []))
    db.close()
    return rows

def run(work,base,member,local):
    if (digest(base),digest(member))!=(BASE_LOCK,MEMBER_LOCK):raise ValueError("scope archive changed")
    target=work/"archive-model-direct-route-audit.jsonl.gz"
    r=json.loads((work/"archive-first-formation-receipt.json").read_text())
    src=gzip.decompress(target.read_bytes())
    if sha256(src).hexdigest()!=r["all_scopes_sha256"]:raise ValueError("native scope census changed")
    with sql(base) as d,sql(member) as m:
        ids={i:(f,l,w,x,s) for i,f,l,w,x,s in d.execute(
             "SELECT id,family,language,word,lexeme_id,sense_id FROM archival_diagnostic")}
        meta={i:(p,s,json.loads(x)) for i,p,s,x in m.execute(
             "SELECT id,pos,archive_status,document_json FROM archive_evidence")}
    original_ids={a["archive_id"] for a in map(json.loads,src.splitlines())}
    targets={(l,w,POS.get(meta[i.rsplit(":",1)[-1]][0].lower()))
             for i,(f,l,w,x,s) in ids.items() if i in original_ids and i.rsplit(":",1)[-1] in meta}
    dbs={l:read_edition(local/("wiki-"+l+".sqlite"),l,targets) for l in ED}
    out=[];enriched=[];counts=Counter()
    for a in map(json.loads,src.splitlines()):
        i=a["archive_id"];f,l,w,x,s=ids[i]
        pic=meta.get(i.rsplit(":",1)[-1]);ob=[];why=None
        if pic and pic[1]=="confirmed" and POS.get(pic[0].lower()):
            p,_,m=pic;g=normal(m.get("sense") or ""); p=POS[p.lower()]
            refs=cited(m)
            for edition,lookup in dbs.items():
                pool=lookup.get((l,w,p),[]);known=refs.get(edition,())
                exact=single_matches(pool,g)
                op=[o for o in exact if (o["line"],o["slot"]) in known or (o["line"],None) in known]
                if len(op)==1:match="exact_gloss_and_original_reference"
                elif len(op)>1:match="multiple_exact_original_references_no_automatic_identity"
                elif len(exact)==1:match="exact_gloss_new_localized_reference"
                elif len(exact)>1:match="multiple_localized_exact_glosses"
                elif pool:match="title_and_pos_without_exact_archival_gloss"
                else:match="no_ordinary_title_at_exact_pos"
                ob.append(dict(edition=edition,status=match,rows=len(pool),proof=op or exact,archived_source_count=len(known)))
            prior=(a["source_route_state"]=="no_unique_exact_archive_gloss_binding")
            sig=[o for o in ob if o["status"]=="exact_gloss_and_original_reference"]
            why="new_exact_original_localized_anchor" if prior and sig else "local_source_audit_no_new_bound_scope"
        else:why="no_confirmed_archive_metadata_or_pos"
        counts[l,why]+=1
        row=dict(scope=i,word=w,family=f,language=l,lexeme=x,sense=s,doc_state=why,
             independent_model_or_frequency_granted=False,observations=ob)
        out.append(row)
        if why=="new_exact_original_localized_anchor":enriched.append(row)
    safe_locators=[{"scope":x["scope"],"language":x["language"],"family":x["family"],"word":x["word"],
             "cited_source_slots":[[p["edition"],p["archive_sha256"],p["line"],p["slot"],p["record_sha256"]]
                for o in x["observations"] if o["status"]=="exact_gloss_and_original_reference" for p in o["proof"]]}
            for x in enriched]
    report=dict(archive_scopes=len(out),exact_original_localized_scope_anchors=len(enriched),
        source_by_language=[[l,k,v] for (l,k),v in sorted(counts.items())],
        available_editions={l:{"database_sha256":p,"raw_source_sha256":s} for l,(p,s) in ED.items()},
        compact_source_slot_sha256=dump(work/"exact-localized-source-locators.jsonl.gz",safe_locators),
        localized_scope_sha256=dump(work/"rebound-localized-exact-archives.jsonl.gz",enriched),
        all_localized_route_status_sha256=dump(work/"localized-model-reading-audit.jsonl.gz",out),
        changed_memberships=0,production_changed=False)
    (work/"localized-model-reading-audit-receipt.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print(report,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","base","member","local"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.base,a.member,a.local)
