"""Enumerate exact moved external opponents already classified in V181."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sqlite3

RANKS=("stage643_model_rank","stage643_working_rank")
LEGACY_PREFIX="stage643:model:"
SEEDS=("tag:en:prefix:negative:in","trah:en:prefix:direction:ad",
       "scrib:en:prefix:away:de","ven:en:prefix:before:prae")

def h(raw):
    return sha256(raw.encode()).hexdigest()

def compile(path):
    c=sqlite3.connect(path.resolve().as_uri()+"?mode=ro&immutable=1",uri=True)
    records=[]
    for n in SEEDS:
        old=LEGACY_PREFIX+n
        histories=[(v,p,json.loads(p)) for v,p in c.execute("SELECT revision,payload FROM stage643_owner_postroot_batch_model_split_history WHERE legacy_model=? ORDER BY revision",(old,))]
        assert histories
        index={}
        for _,_,d in histories:
            index.update(d["exact_scope_routing"])
        assert old in index.values()
        rank={}
        for t in RANKS:
            arc,=c.execute("SELECT payload FROM stage643_original_cap_model_disposition WHERE model=? AND rank_table=?",(old,t)).fetchone()
            live,=c.execute("SELECT payload FROM stage643_current_recorded_pool WHERE model=? AND rank_table=?",(old,t)).fetchone()
            before=json.loads(arc)["recorded_competitors"]
            now=json.loads(live)["recorded_competitors"]
            moved=[]
            for e in before:
                if e in now: continue
                assert e[0]=="external"
                q=[(key,p,json.loads(p)) for key,p in c.execute("SELECT id,payload FROM stage643_v181_reconciled_census WHERE json_extract(payload,'$.reference')=?",(e[1],))]
                opts=[(key,p,x.get("v181_whole_typed_model") or x.get("whole_typed_model")) for key,p,x in q if
                      (x.get("v181_whole_typed_model") or x.get("whole_typed_model")) in set(index.values())-{old}]
                assert len(opts)==1,(old,e,opts)
                key, raw, child=opts[0]
                dst,=c.execute("SELECT payload FROM stage643_current_recorded_pool WHERE rank_table=? AND model=?",(t,child)).fetchone()
                assert json.loads(dst)["recorded_competitors"].count(e)==1
                moved.append({"opponent":e,"child":child,"document":key,"document_sha256":h(raw)})
            assert moved
            rank[t]=dict(archive_sha256=h(arc),opponents_before=before,retained=now,moved=moved)
        records.append(dict(model=old,events=[dict(revision=v,sha256=h(p)) for v,p,_ in histories],ranks=rank))
    return records

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("original",type=Path);p.add_argument("output",type=Path);a=p.parse_args()
    a.output.write_text(json.dumps(compile(a.original),ensure_ascii=False,indent=2,sort_keys=True)+"\n",encoding="utf-8")
