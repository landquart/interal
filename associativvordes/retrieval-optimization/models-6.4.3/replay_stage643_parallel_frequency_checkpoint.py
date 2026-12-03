"""Replay the checkpoint using the original pinned frequency_lookup.py implementation."""
import argparse, hashlib, importlib.util, json, pathlib, sqlite3, time
from collections import Counter

HERE=pathlib.Path(__file__).parent
def sha(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def replay(lookup_path,db_path,base_path,out):
    expected=json.loads((HERE/"stage643-parallel-recovery-checkpoint-20261203.json").read_text())
    rec=expected["receipt"]
    assert sha(lookup_path)=="6ed9c9808f3ea97ffac7f5907c0288d77988dfadaeb5eaeeecd2b11fdecdc204"
    assert sha(db_path)==rec["frequency_replay"]["frequency_db_sha256"]
    assert sha(base_path)=="dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1"
    spec=importlib.util.spec_from_file_location("locked_frequency_lookup",lookup_path)
    f=importlib.util.module_from_spec(spec);spec.loader.exec_module(f)
    t=time.monotonic();n=0;bad=0;rows=[]
    with sqlite3.connect(f.ro(db_path),uri=True) as db, sqlite3.connect(f.ro(base_path),uri=True) as base:
        for l,w,m,p in base.execute("select * from spelling_frequency order by language,word,mode"):
            n+=1
            if json.loads(p)!=f.lookup(db,l,w,m):bad+=1
        assert n==rec["frequency_replay"]["profiles"] and bad==0
        for family,l,w,upper in expected["spelling_caps"]:
            r=f.lookup(db,l,w)
            sources=[json.loads(p) for p, in db.execute("select payload from source where language=? order by ordinal",(l,))]
            obs={o["source"]:None if any(h["match"]!="exact" for h in o["hits"]) else o["upper_IPM"] for o in r["observations"]}
            r["conservative_spelling_profile"]=f.calculate(sources,obs)
            assert abs(r["conservative_spelling_profile"]["F"][1]-upper)<1e-10
            r["family"]=family
            r["membership_or_model_assigned"]=False
            r["source_ambiguity_preserved"]=True
            rows.append(r)
    raw=(json.dumps(rows,ensure_ascii=False,indent=2)+"\n").encode()
    assert hashlib.sha256(raw).hexdigest()==rec["frequency_replay"]["profile_artifact_sha256"]
    if out.exists():raise ValueError("refusing to overwrite an existing checkpoint")
    out.write_bytes(raw)
    return dict(replayed_profiles=n,mismatches=bad,new_spelling_profiles=len(rows),seconds=time.monotonic()-t,formula_unchanged=True,source_artifact_sha256=sha(out))
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for flag in ("lookup","frequency-db","base-db","out"):p.add_argument("--"+flag,type=pathlib.Path,required=True)
    a=p.parse_args()
    print(json.dumps(replay(a.lookup,a.frequency_db,a.base_db,a.out),indent=2))
