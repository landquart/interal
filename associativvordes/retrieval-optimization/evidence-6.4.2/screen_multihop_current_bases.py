"""Find strict exact-archive base candidates for modern multi-hop paths."""
from argparse import ArgumentParser
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import unicodedata as U
from intake_stage642 import dump

LOCAL_FORMS={"af","affix","compound","prefix","suffix"}
POS={"noun":"NOUN","verb":"VERB","adj":"ADJ","adv":"ADV"}
def written(w):
    return U.normalize("NFC",w).lower()

def read(db,query,lang,word,pos):
    if not query.startswith("et11:element:") or pos not in POS:return []
    q=query.replace(":element:",":family:",1)
    rows=db.execute("""SELECT x.family,x.lexeme,x.sense,a.id,a.pos,a.document_json
        FROM development_archive_crosswalk x JOIN archive_evidence a ON a.id=x.archive_id
        WHERE x.family=? AND x.language=? AND x.word=?
        AND x.linkage IN ('exact_archival_scope','exact_archival_scope_with_editorial_note')
        AND a.archive_status='confirmed'""",(q,lang,word))
    return [{"family":f,"lexeme":lex,"sense":s,"archive_id":a,"archive_pos":p,
             "archive_gloss":json.loads(doc)["sense"]} for f,lex,s,a,p,doc in rows if p.upper()==POS[pos]]

def run(work):
    raw=gzip.decompress((work/"multihop-reopened-articles.jsonl.gz").read_bytes())
    proof=json.loads((work/"multihop-reopened-articles-receipt.json").read_text())
    if sha256(raw).hexdigest()!=proof["uncompressed_sha256"]:raise ValueError("multi-hop archive changed")
    out=[];counts=Counter()
    with sqlite3.connect((work/"experimental-evidence.sqlite").resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as db:
        for r in map(json.loads,raw.splitlines()):
            if r["lane"]!="article_chain_unique_heads_current_boundary_pending":continue
            q,l,w=(r[k] for k in ("query","language","word"))
            base,terminal=r["articles"][-2:]
            bl,bw=terminal["source"]
            attested=read(db,q,bl,bw,base["pos"])
            existing=read(db,q,l,w,terminal["pos"])
            if existing:status="retained_existing_archival_scope_no_novelty"
            elif bl!=l or terminal["relation"] not in LOCAL_FORMS:status="not_same_language_explicit_formation"
            elif not any(written(w).startswith(written(bw)+sep) or written(w).endswith(sep+written(bw)) for sep in ("","-"," ")):
                status="no_unchanged_written_edge_component"
            elif not attested:status="no_same_family_archival_base_at_exact_pos"
            elif len(attested)!=1:status="ambiguous_archived_base_exact_scope"
            else:status="archive_anchored_exact_current_formation_pending_source_reading_alignment"
            counts[status]+=1
            out.append({**r,"verified_archive_base":attested,"retained_existing":existing,"formal_decision":status})
    if len(out)!=646:raise ValueError("lost reviewable chain cohort")
    final={"records":len(out),"formal_classification":dict(counts),
        "output_uncompressed_sha256":dump(work/"screened-multihop-current-bases-646.jsonl.gz",out),
        "published_memberships_changed":0}
    (work/"screened-multihop-current-bases-receipt.json").write_text(json.dumps(final,sort_keys=True,indent=2)+"\n")
    print(final)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__);p.add_argument("--work",type=Path,required=True)
    run(p.parse_args().work)
