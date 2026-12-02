"""Group remaining native prose slots with their exact original anchors."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
from intake_stage642 import dump

def run(work):
    b=gzip.decompress((work/"native-open-readings-220.jsonl.gz").read_bytes())
    proof=json.loads((work/"native-open-readings-receipt.json").read_text())
    if sha256(b).hexdigest()!=proof["output_uncompressed_sha256"]:raise ValueError("scope worklist changed")
    d=sqlite3.connect((work/"experimental-evidence.sqlite").resolve().as_uri()+"?mode=ro&immutable=1",uri=True)
    slots={}
    for x in map(json.loads,b.splitlines()):
        f=x["query"].replace(":element:",":family:",1)
        for a in x["reading_options"]:
            for s in a["senses"]:
                k=(f,x["language"],a["archive_sha256"],a["line"],s["slot"])
                prior=d.execute("SELECT status FROM source_article_slot WHERE exact_family=? AND language=? AND archive_sha=? AND line=? AND slot=?",k).fetchone()
                if prior not in {("requires_review",),("confirmed_documentary_current_correspondence",),("insufficient_evidence",)}:continue
                if k in slots:continue
                routes=[r for r in x["candidate_routes"] if r["line"]==a["line"] and r["raw_sha256"]==a["raw_sha256"]]
                evidence=[]
                for r in routes:
                    ll,ww=(r.get("anchor") or r["key"])
                    bound=[{"id":u,"lexeme":lex,"sense":sense,"pos":p,"gloss":json.loads(doc)["sense"]}
                        for u,lex,sense,p,doc in d.execute("""SELECT a.id,x.lexeme,x.sense,a.pos,a.document_json
                              FROM development_archive_crosswalk x JOIN archive_evidence a ON a.id=x.archive_id
                              WHERE x.family=? AND x.language=? AND x.word=? AND a.archive_status='confirmed'
                              AND x.linkage IN ('exact_archival_scope','exact_archival_scope_with_editorial_note')""",(f,ll,ww))]
                    evidence.append({"source_route":r,"earlier_exact_anchors":bound})
                if s["form_of"] or s["alt_of"]:cls="inflection_or_alternate_needs_independent_lexical_head"
                elif not evidence:cls="no_route_at_exact_article"
                elif not any(r["earlier_exact_anchors"] for r in evidence):cls="route_needs_exact_earlier_anchor"
                else:cls="exact_article_and_archive_anchor_pending_boundary"
                slots[k]={"family":f,"query":x["query"],"language":x["language"],"word":x["word"],"evidence":evidence,
                    "source":{"archive_sha256":a["archive_sha256"],"raw_sha256":a["raw_sha256"],"line":a["line"],"pos":a["pos"],**s},
                    "class":cls,"published_membership_changed":False}
    rows=list(slots.values())
    if len(rows)!=240:raise ValueError("leftover exact cohort changed")
    d.close()
    for x in rows:
        c=x["class"];s=x["source"]
        e=[((a["source_route"].get("anchor") or a["source_route"]["key"])[1],a["source_route"]["construction"], [(a["pos"],a["gloss"]) for a in a["earlier_exact_anchors"]]) for a in x["evidence"]]
        print(x["language"],x["family"].split(":")[-1],x["word"],s["line"],s["slot"],s["pos"],' '.join(s["glosses"])[:210],c,str(e)[:300],sep=" | ")
    receipt={"records":len(rows),"class_counts":dict(Counter(r["class"] for r in rows)),
      "uncompressed_sha256":dump(work/"remaining-native-exact-240.jsonl.gz",rows),"published_memberships_changed":0}
    (work/"remaining-native-exact-receipt.json").write_text(json.dumps(receipt,sort_keys=True,indent=2)+"\n")

if __name__=="__main__":
    p=ArgumentParser(description=__doc__);p.add_argument("--work",type=Path,required=True)
    run(p.parse_args().work)
