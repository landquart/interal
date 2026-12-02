"""Experimental, exact-scope read view; overrides never propagate to another sense."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sqlite3

def objects(d,sql,args):
    cols=[c for c in d.execute(sql,args).description]
    return [dict(zip((c[0] for c in cols),r)) for r in d.execute(sql,args)]

def lookup(d,family,lang,word,lexeme=None,sense=None,source=None):
    if (lexeme is None)!=(sense is None) or "" in (lexeme,sense):
        raise ValueError("both lexeme and sense IDs are required for an authority decision")
    if source and (len(source)!=3 or lexeme is not None):
        raise ValueError("give either one exact article slot or both registry IDs")
    q=family.replace(":family:",":element:",1) if family.startswith("et11:family:") else family
    k=(family,lang,word)
    result={"scope":k,"candidate_layers":objects(d,"SELECT layer, count(*) AS witness_count FROM search_evidence WHERE query=? AND language=? AND word=? GROUP BY layer",(q,lang,word)),
       "published_membership_changed":False,"exact_resolution":None}
    if lexeme is not None:
        k+=lexeme,sense
        new=objects(d,"SELECT id,disposition FROM annotation_assertion WHERE exact_family=? AND language=? AND word=? AND lexeme=? AND sense=?",k)
        decisions=objects(d,"SELECT id,status FROM original_owner_decision WHERE exact_family=? AND language=? AND word=? AND lexeme=? AND sense=?",k)
        review=objects(d,"SELECT id,evidence_status,frequency_state FROM scoped_batch_outcome WHERE exact_family=? AND language=? AND word=? AND lexeme=? AND sense=?",k)
        archival=objects(d,"""SELECT x.development_id,a.id AS archive_id,a.archive_status FROM development_archive_crosswalk x
              JOIN archive_evidence a ON a.id=x.archive_id WHERE x.family=? AND x.language=? AND x.word=? AND x.lexeme=? AND x.sense=?
              AND x.linkage IN ('exact_archival_scope','exact_archival_scope_with_editorial_note')""",k)
        boundary=objects(d,"SELECT id,status FROM archived_boundary_evidence WHERE target_family=? AND language=? AND word=? AND lexeme=? AND sense=?",k)
        addendum=objects(d,"""SELECT a.id,a.status FROM archive_boundary_addendum a JOIN archived_boundary_evidence b ON a.id=b.id
            WHERE b.target_family=? AND b.language=? AND b.word=? AND b.lexeme=? AND b.sense=?""",k)
        boundary_owner=objects(d,"""SELECT a.id,a.verdict,a.reason_code FROM owner_boundary_resolution a
              JOIN archived_boundary_evidence b ON a.id=b.id
              WHERE b.target_family=? AND b.language=? AND b.word=? AND b.lexeme=? AND b.sense=?""",k)
        if any(x["disposition"]=="owner_rejected" for x in new) or any(x["status"]=="excluded" for x in decisions):
            verdict="exact_owner_exclusion"
        elif any(x["status"]=="eligible" for x in decisions):
            verdict="exact_owner_inclusion"
        elif any(x["disposition"]=="owner_accepted_not_independently_verified" for x in new):
            verdict="exact_owner_inclusion_documentary_hold"
        elif boundary_owner:
            verdict=boundary_owner[0]["verdict"]
        elif any(x["archive_status"]=="confirmed" for x in archival):
            verdict="prior_archive_exact_confirmation"
        elif any(x["archive_status"]=="excluded" for x in archival):
            verdict="prior_archive_exact_exclusion"
        elif any(x["evidence_status"]=="confirmed" for x in review):
            verdict="experimental_documentary_support"
        else:
            verdict="insufficient_exact_evidence"
        result["exact_resolution"]={"verdict":verdict,"lexeme_id":lexeme,"sense_id":sense,
                  "owner_decisions":decisions,"archive":archival,"scoped_evidence":review,"annotations":new,"archived_boundary_research":boundary,"archive_boundary_addendum":addendum,"exact_owner_boundary":boundary_owner}
    elif source is not None:
        k+=tuple(source)
        native=objects(d,"SELECT status FROM source_article_slot WHERE exact_family=? AND language=? AND word=? AND archive_sha=? AND line=? AND slot=?",k)
        english=objects(d,"SELECT status FROM english_affix_reading WHERE exact_family=? AND language=? AND word=? AND archive_sha=? AND line=? AND slot=?",k)
        extended=objects(d,"SELECT status,frequency_state FROM extended_article_reading WHERE exact_family=? AND language=? AND word=? AND archive_sha=? AND line=? AND slot=?",k)
        result["exact_resolution"]={"verdict":(native or english or extended or [{"status":"insufficient_exact_evidence"}])[0]["status"],
                            "exact_article_locator":source,"stable_registry_id_assigned":False,
                            "additional_research":extended}
    return result

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--db",type=Path,required=True)
    for x in ("family","lang","word"):p.add_argument(x)
    for x in ("lexeme","sense","article-sha"):p.add_argument("--"+x)
    p.add_argument("--line",type=int)
    p.add_argument("--slot",type=int)
    a=p.parse_args()
    args=(a.article_sha,a.line,a.slot)
    if any(x is not None for x in args) and not all(x is not None for x in args):p.error("exact dictionary location requires --article-sha --line --slot")
    with sqlite3.connect(a.db.resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as db:
        print(json.dumps(lookup(db,a.family,a.lang,a.word,a.lexeme,a.sense,args if a.article_sha else None),indent=2,ensure_ascii=False))
