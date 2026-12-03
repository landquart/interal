"""Reconcile first-model applications against locked development-only archive.
Does not apply membership evidence, unassigned models, or frequency candidates.
"""
import argparse, gzip, hashlib, json, sqlite3
from pathlib import Path
from collections import Counter

ROOT=Path(__file__).resolve().parent
HEAD="22f6ca9f42f0aa767d9aa996abe39d841bfc007f"
BASE="dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1"
LANE="8ccbdedfd0ba4180698ee0313d412c898ea01bdd089155733cba454f95527c60"
FILES={3:"eight-stream-3-vert-models.json",5:"eight-stream-5-cohort.json"}

def sha(data):
    return hashlib.sha256(data).hexdigest()

def reconcile(base, archived_groups, out):
    with base.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest()!=BASE: raise ValueError("archive drift")
    raw=gzip.decompress(archived_groups.read_bytes())
    if sha(raw)!=LANE: raise ValueError("blocker lane drift")
    groups={q["old_model"]:q for q in map(json.loads,raw.splitlines())}
    pending={scope:g for g in groups.values() for scope in g["scopes_awaiting_current_formative_proof"]}
    bindings={}; changes=Counter(); pins={}
    with sqlite3.connect(base.resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as db:
        for stream,file in FILES.items():
            raw=(ROOT/file).read_bytes(); pins[file]=sha(raw); pack=json.loads(raw)
            if pack.get("head",pack.get("parent_sha"))!=HEAD or pack["production_changed"]: raise ValueError("packet drift")
            for r in pack["records"]:
                i=r["scope"]
                old=r.get("archival_group",r.get("old_model"))
                if i in bindings or i not in pending or pending[i]["old_model"]!=old: raise ValueError("not unique pending model")
                if not r["development_only"] or r["membership_changed"] or r["frequency_transferred"] or r.get("frequency_F") is not None:
                    raise ValueError("not formation-only")
                q=db.execute("select family,language,word,lexeme_id,sense_id,role,model_id,status,payload from archival_diagnostic where id=? and split='development'",(i,)).fetchone()
                if not q or q[:5]!=tuple(r[k] for k in ("family","language","word","lexeme","sense")) or q[5]=="base" or q[6]!=old or q[7]!="derivative_working_only":
                    raise ValueError("identity or archive policy drift")
                payload=json.loads(q[8])
                if payload["source_status"]!="confirmed" or payload["gloss"]!=r.get("archived_gloss",r.get("gloss")): raise ValueError("gloss or authority drift")
                prefix="stage643:model:"+r["family"].split(":")[-1]+":"+r["language"]+":"
                if not r["documented_model"].startswith(prefix) or not r["documented_first_component"]: raise ValueError("scope mismatch")
                bindings[i]=dict(scope=i,old_model=old,source_stream=stream,model=r["documented_model"],first_component=r["documented_first_component"],frequency_F=None)
                changes[old]+=1
    revised=[]
    transition=Counter()
    for old in sorted(changes):
        g=groups[old]; old_status=g["first_actual_blocker"]
        apply=sorted(set(g["scopes_awaiting_current_formative_proof"])&bindings.keys())
        remaining=sorted(set(g["scopes_awaiting_current_formative_proof"])-bindings.keys())
        if len(apply)!=changes[old]: raise ValueError("scope lost")
        after="original_lexeme_frequency_unresolved" if not remaining and old_status=="earliest_model_documentation_needed" else old_status
        transition[old_status+" -> "+after]+=1
        revised.append(dict(old_model=old,applied_scopes=apply,remaining_formation_scopes=remaining,before=old_status,after=after))
    if {i for g in revised for i in g["applied_scopes"]}!=bindings.keys(): raise ValueError("reconciliation incomplete")
    receipt=dict(head=HEAD,base_sha256=BASE,archival_blocker_input_sha256=LANE,input_packets=pins,records=len(bindings),
                 by_stream=dict(Counter(r["source_stream"] for r in bindings.values())),archival_status_transitions=dict(transition),
                 touched_archival_model_pools=revised,patched_model_rows=sorted(bindings.values(),key=lambda x:x["scope"]),
                 phase="reconciled development-only overlay; not canonical index",membership_changed=False,frequency_changed=False,
                 working_representatives_recomputed=False,globally_certified=0,production_changed=False)
    tmp=out.with_suffix(".tmp"); tmp.write_text(json.dumps(receipt,sort_keys=True,ensure_ascii=False,indent=2)+"\n",encoding="utf-8");tmp.replace(out)
    print(receipt["records"],receipt["by_stream"],receipt["archival_status_transitions"])

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("base","archived-groups","out"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    reconcile(a.base,a.archived_groups,a.out)
