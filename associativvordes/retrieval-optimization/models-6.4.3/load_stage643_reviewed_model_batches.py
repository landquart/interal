"""Opt-in registry for checksum-approved development formation packets."""
import json
from hashlib import sha256
from pathlib import Path
from integrate_stage643_development_ledger import cap_from_base

APPROVED = {
 "33b44683c9095701881db991c2400a2d587d7af43f0c5d8c5a6f0d139f032272":
 frozenset(f"et11:membership:{n}" for n in (2736,10776,6726)),
 "1e47a9f32e44055c3097c64485d77f6da7159f06190e9a790eb6969fdb7d6bec":
 frozenset(f"et11:membership:{n}" for n in (12293,12558)),
 "63d6378e09ef2d4070053dde51c2e1d316ed5b0dbdb45a4509359fdb19be70c6":
 frozenset(f"et11:membership:{n}" for n in (399,4967,8326,9662,10415,11001,11006,11309,11458,12627)),
 "1e6a47ce93eccab5a3d3b957416d6925cec7b1ff87d4a7d2de51689235ac1330":
 frozenset(f"et11:membership:{n}" for n in (10451,12294,12555)),
 "5ede3a7205e6cfbd8a8ae0f4d52b6d7d9ffb26ab4d3ac91d347291031b169cc1":
 frozenset(f"et11:membership:{n}" for n in (4942,1132,5581,259,4111)),
 "2bb73c126bbd4b5dbb938aced53c339d5a0a72cc8e2d94b8e3de958b9a4fe665":
 frozenset(f"et11:membership:{n}" for n in (12642,8844,3370,936,12456,4452,10202,10201)),
 "2b12187be0e2b34dee56003011ba8d622504e102e4d55fb3686b4d3e9d1b6415":
 frozenset(f"et11:membership:{n}" for n in (1005,1007,2699,3873,12677,4343,3872,9560)),
 "d5c38bbdbe6ae4165abb1a4f943d6612e9a7bfe1946f9117f5cedd3c49409b6f":
 frozenset(f"et11:membership:{n}" for n in (3362,1721,1368,6742,9992,1308,12530,8322)),
 "cea048d546535de31fc656d29d182445ef7405b4aa70837a3bffaa2946d5e201":
 frozenset(f"et11:membership:{n}" for n in (4380,5688,12647)),
 "5667f97aba7d2d57ebab947c386b7bc803336b98f07eff9ee41168838c5b428b":
 frozenset(f"et11:membership:{n}" for n in (5716,5769,3937,5307,4448,11227)),
 "de993d184cca006a24d01e62fe5af520e7e173492dbb26f1bb79ffec8a763be2":
 frozenset(f"et11:membership:{n}" for n in (12299,1091,856,7483,12845,10449)),
}
EXCLUSIONS=(
 "owner-exact-model-decisions-20261203-exclusions.jsonl.gz",
 "owner-exact-model-decisions-20261203-derivative-rank-exclusions.jsonl.gz",
)

def load_model_batches(paths, db, archived, reviewed, groups, work):
    if not paths:return {}
    if db is None:raise ValueError("reviewed packets require locked development archive")
    import gzip
    excluded=set()
    for name in EXCLUSIONS:
        with gzip.open(work/name,"rt",encoding="utf-8") as h:
            excluded.update((q["language"],q["word"].casefold()) for q in map(json.loads,h))
    pending={i:g["old_model"] for g in groups for i in g["scopes_awaiting_current_formative_proof"]}
    out={}
    for path in paths:
        raw=Path(path).read_bytes(); lock=APPROVED.get(sha256(raw).hexdigest())
        if lock is None:raise ValueError("reviewed model packet not checksum-approved")
        p=json.loads(raw)
        if any(p[k] for k in ("production_changed","membership_changed","frequency_changed",
                               "global_representative_certified","applied_to_experimental_registry")):
            raise ValueError("only development model evidence is allowed")
        seen=set()
        for q in p["records"]:
            i=q["scope"]; old=q["old_model"];la=q["language"];word=q["word"]
            if (i not in lock or i in out or i in reviewed or pending.get(i)!=old or not q["development_only"]
                or q["authority"]!="exact_confirmed_archive_scope" or q["frequency_F"] is not None
                or (la,word.casefold()) in excluded):
                raise ValueError("reviewed model scope already decided, protected or outside approved packet")
            r=db.execute("select role,status,model_id from archival_diagnostic where id=? and split='development'",(i,)).fetchone()
            if not r or r!= (q["role"],"derivative_working_only",old) or r[0]=="base" or r[1]!=q["base_status"]:
                raise ValueError("reviewed model scope not eligible")
            key=q["documented_model"];component=q["documented_first_component"]
            if not key.startswith("stage643:model:"+q["family"].split(":")[-1]+":"+la+":") or not component:
                raise ValueError("reviewed model key drift")
            bind=dict(q,evidence_lane="reviewed_checksum_approved_development_formation")
            bind["spelling_upper_F"]=cap_from_base(archived(db,bind,old))
            out[i]=bind;seen.add(i)
        if seen!=lock or len(seen)!=p["bindings"]:raise ValueError("reviewed model packet scope loss")
    return out
