"""Audit exact authority/reading controls on the real rebuilt 6.4.2 overlay."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
import sqlite3
from lookup_stage642 import lookup

def audit(d):
    stats=Counter()
    for f,l,w,u,s,state in d.execute("SELECT exact_family,language,word,lexeme,sense,status FROM original_owner_decision"):
        require="exact_owner_inclusion" if state=="eligible" else "exact_owner_exclusion"
        act=lookup(d,f,l,w,u,s)["exact_resolution"]
        if act["verdict"]!=require or len(act["owner_decisions"])!=1:
            raise ValueError(f"{u}:{s}: source owner authority changed")
        if lookup(d,f,l,w,u,"audit:unknown-sense")["exact_resolution"]["owner_decisions"]:
            raise ValueError("homonym or incorrect sense drew an owner decision")
        if lookup(d,f,l,w)["exact_resolution"] is not None:raise ValueError("unscoped lookup returned authority")
        stats["original_owner_authority"]+=1
        stats["wrong_sense_controls"]+=1
        stats["unscoped_controls"]+=1
    for f,l,w,s,line,slot,state in d.execute("SELECT exact_family,language,word,archive_sha,line,slot,status FROM source_article_slot"):
        if lookup(d,f,l,w,source=(s,line,slot))["exact_resolution"]["verdict"]!=state:
            raise ValueError(f"{s}:{line}#{slot}: source reading changed")
        if lookup(d,f,l,w,source=(s,line,999999))["exact_resolution"]["verdict"]!="insufficient_exact_evidence":
            raise ValueError("binding transferred to another reading slot")
        stats["dictionary_article_slot_controls"]+=1
        stats["outside_slot_controls"]+=1
    for f,l,w,s,line,slot,state in d.execute("SELECT exact_family,language,word,archive_sha,line,slot,status FROM english_affix_reading"):
        if lookup(d,f,l,w,source=(s,line,slot))["exact_resolution"]["verdict"]!=state:
            raise ValueError("Lost English article slot")
        stats["english_affix_scope_controls"]+=1
    for f,l,w,u,s,state in d.execute("SELECT target_family,language,word,lexeme,sense,status FROM archived_boundary_evidence"):
        q=lookup(d,f,l,w,u,s)["exact_resolution"]
        if len(q["archived_boundary_research"])!=1 or q["archived_boundary_research"][0]["status"]!=state:
            raise ValueError("archival boundary evidence not accessible by exact scope")
        # No proposed result casts an unassigned archived scope as currently approved.
        if q["verdict"]=="experimental_documentary_support" and not q["scoped_evidence"]:
            raise ValueError("boundary research silently promoted")
        stats["archived_boundary_controls"]+=1
    for f,l,w,s,line,slot,state,freq in d.execute("SELECT exact_family,language,word,archive_sha,line,slot,status,frequency_state FROM extended_article_reading"):
        got=lookup(d,f,l,w,source=(s,line,slot))["exact_resolution"]
        if got["additional_research"]!=[{"status":state,"frequency_state":freq}] or got["stable_registry_id_assigned"]:
            raise ValueError("extended documentary evidence not bound to its exact article slot")
        if lookup(d,f,l,w,source=(s,line,999999))["exact_resolution"]["additional_research"]:
            raise ValueError("extended evidence transferred to another slot")
        if lookup(d,f,l,w+" (a different lexical title)",source=(s,line,slot))["exact_resolution"]["additional_research"]:
            raise ValueError("extended evidence transferred to another vocabulary item")
        stats["extended_article_scope_controls"]+=1
        stats["extended_outside_slot_controls"]+=1
    if stats["extended_article_scope_controls"]!=185:raise ValueError("missing extended exact controls")
    for f,l,w,u,s,state in d.execute("""SELECT a.target_family,a.language,a.word,a.lexeme,a.sense,b.status
        FROM archive_boundary_addendum b JOIN archived_boundary_evidence a ON a.id=b.id"""):
        q=lookup(d,f,l,w,u,s)["exact_resolution"]
        if len(q["archive_boundary_addendum"])!=1 or q["archive_boundary_addendum"][0]["status"]!=state:
            raise ValueError("addendum lost exact archive scope")
        if lookup(d,f,l,w,u,"audit:wrong-sense")["exact_resolution"]["archive_boundary_addendum"]:
            raise ValueError("addendum transferred to another sense")
        stats["archive_addendum_controls"]+=1
    if stats["archive_addendum_controls"]!=9:raise ValueError("missing archived boundary addendum")
    for f,l,w,u,s,v,reason in d.execute("""SELECT a.target_family,a.language,a.word,a.lexeme,a.sense,b.verdict,b.reason_code
        FROM owner_boundary_resolution b JOIN archived_boundary_evidence a ON a.id=b.id"""):
        got=lookup(d,f,l,w,u,s)["exact_resolution"]
        if got["verdict"]!=v or got["exact_owner_boundary"][0]["reason_code"]!=reason:
            raise ValueError("owner boundary lost exact current scope or reason")
        if lookup(d,f,l,w,u,"audit:different-sense")["exact_resolution"]["exact_owner_boundary"]:
            raise ValueError("owner boundary reached a different sense")
        if lookup(d,f,l,w)["exact_resolution"] is not None:raise ValueError("unscoped owner boundary output")
        stats["owner_boundary_resolution_controls"]+=1
    if stats["owner_boundary_resolution_controls"]!=6:raise ValueError("owner boundary review incomplete")
    if tuple(stats[k] for k in ("original_owner_authority","dictionary_article_slot_controls","english_affix_scope_controls","archived_boundary_controls"))!=(103,303,15,76):
        raise ValueError("scope census changed")
    if d.execute("PRAGMA integrity_check").fetchone()!=("ok",) or d.execute("PRAGMA foreign_key_check").fetchone():
        raise ValueError("evidence database failed integrity")
    return {"actual_scopes":dict(stats),"published_memberships_changed":0,"production_changed":False}

if __name__=="__main__":
    p=ArgumentParser(description=__doc__);p.add_argument("--db",type=Path,required=True)
    a=p.parse_args()
    with sqlite3.connect(a.db.resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as db:
        print(json.dumps(audit(db),sort_keys=True,indent=2))
