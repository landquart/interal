"""Reproduce the legacy 1/5/25/100 finite source identities, not normative builds."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256, file_digest
import json
from pathlib import Path
import sqlite3

LEVELS=(1,5,25,100)
LANG={"de","en","es","fr","it","ru"}
ROLES={"affix_source","postposition_source","preposition_source","root_source"}
PIN_CAT="328e40fe01297e9b4341af3edf465f5848352aea990884edd384b6dfbee6ccef"
PIN_META={
"scaling-stage-6.1/manifest.json":"3d7e06edd8efbd6a5198629bae1bdf24c593c501b565283819c6be8669dfd8dd",
"scaling-stage-6.2/experiment-receipt.json":"262561aa2932f7cef4f9161486186fd8ed48498d67106260b8f1e33e93879a45",
"scaling-stage-6.3/final-local-receipt.json":"0bc5fa0438ac6432ae4c9cc1d7937bd4235b3e20ad722f39c9ead398a1b3eff7",
"scaling-stage-6.4/closure-receipt.json":"5caeb19fec0188241c6d44bfe261bc6ec7a2036f79958b79f8ab7fd8a7b332d4",
"scaling-stage-6.4/receipts/native100-receipt.json":"f68cfe3a7caeb00284c6b58f4d47105110746aee42026e0574cecda115641505",
"scaling-stage-6.4/receipts/typed100-receipt.json":"c078f22d909142090575f7ab3f01aee9c7d4019523ee7d6cbbd07e08d70a42d0",
}
HIST_HASH={
1:"2a237ef5206e90e96e0b8be6124261a6c7db4914a90fd8d5c1b27c5f9965e6c0",
5:"8f7f626837894fc9ddc2546f22ceac8b2f4c618376998bf02dc5934f2ad5ac0e",
25:"5095e1ee54276f173dda1b4132b17b11ab395ec349bd8fb823a74cf4a9d8b9de",
100:"c3b4095452183a79deff2f88230f3593728764fa0b455f340a38e0dd6d5e23d5",
}
INTEGRATION="18be5ec8b6e82ef3373a5e3e05b86b6c4bb0a2ba"
LATEST_MODEL="6247b204aa0aa32a942579cdc40167a648bbce9868d86f792d0133f79bc86030"
LATEST_BLOCKERS="68c6e854e1cdba32c3eb6e755b2c3bec452a76deec3c03e0430f3158a8ba94d5"

def need(ok,message):
    if not ok: raise ValueError(message)

def ceiling(n,p):
    return (n*p+99)//100

def digest_text(rows):
    return sha256("\n".join(rows).encode()).hexdigest()

def checksum(path):
    with path.open("rb") as f: return file_digest(f,"sha256").hexdigest()

def safe_authorizer(action, a, b, database, trigger):
    if action==sqlite3.SQLITE_SELECT:
        return sqlite3.SQLITE_OK
    allowed={"id","language","source_role","normative_status","canonical_element_id"}
    if action==sqlite3.SQLITE_READ and database=="main" and a=="unit" and b in allowed:
        return sqlite3.SQLITE_OK
    return sqlite3.SQLITE_DENY

def read_units(p):
    need(checksum(p)==PIN_CAT,"100% historical catalog SHA drift")
    with sqlite3.connect(p.resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as db:
        db.set_authorizer(safe_authorizer)
        return db.execute("select id, language, source_role, normative_status, canonical_element_id from unit").fetchall()

def scope_manifest(units, prior):
    hist=[];typed=defaultdict(list); languages={}
    for id_,lang,role,status,canonical in units:
        need(id_ not in languages,"duplicate unit identity")
        languages[id_]=lang
        need(status=="not_assessed" and canonical is None,"catalog cannot prove normative scope")
        if id_.startswith("E:"):
            need(role=="historical_anchor","historical role drift")
            bare=id_[2:]
            hist.append((sha256(("interal-61-native-v1:"+bare).encode()).hexdigest(),bare))
        elif id_.startswith("W:"):
            _,ed,raw_line=id_.split(":")
            need(ed in {"de","ru"} and raw_line.isascii() and raw_line.isdecimal() and int(raw_line)>0 and role in ROLES,"unexpected typed source reference")
            cl=lang if lang in LANG else "other_source_languages"
            line=int(raw_line)
            priority=sha256(f"interal-stage61-element-source-frame-v1\0{ed}\0{line}".encode()).hexdigest()
            typed[ed,role,cl].append((priority,line,id_))
        else:
            raise ValueError("unscoped unit")
    hist.sort()
    for items in typed.values():items.sort()
    past=set(); out={}
    for p in LEVELS:
        ref=prior["prefixes"][str(p)]
        h=[id_ for _,id_ in hist[:ceiling(len(hist),p)]]
        th=digest_text(h)
        need(th==HIST_HASH[p],"exact historical prefix digest mismatch")
        t={i for rows in typed.values() for _,_,i in rows[:ceiling(len(rows),p)]}
        both={"E:"+i for i in h}|t
        need(past<both and (len(h),len(t),len(both))==(ref["historical"],ref["typed"],ref["total"]),"historical/typed frame not nested or counts drift")
        past=both
        lang=Counter(languages[i] if languages[i] in LANG else "other_source_languages" for i in both)
        need(LANG<=lang.keys(),"missing control language in source scope")
        out[str(p)]=dict(source_units=len(both), historical_units=len(h), typed_units=len(t),
             measured_source_percent=100*len(both)/len(units),h_prefix_historical_pin_sha256=th,
             independently_reconstructed_typed_ids_sha256=digest_text(sorted(t)),
             independently_reconstructed_combined_ids_sha256=digest_text(sorted(both)),
             inherited_combined_serialization_sha256=ref["sha256"],
             inherited_combined_serialization_hash_recomputed=False, source_units_by_control_lane=dict(lang))
    need(past==languages.keys(),"100% source-unit census loss")
    return out, len(typed)

def run(repo,catalog,current):
    recs=[]
    for n,h in PIN_META.items():
        p=repo/n
        need(checksum(p)==h,n+" identity drift")
        recs.append(json.loads(p.read_bytes()))
    stage1,stage2,stage3,stage4,h100,t100=recs
    finite=stage2["stage61FiniteFrame"]
    need(stage1["fullDenominator"] is None and finite["normativeDenominator"] is None and
        stage4["gates"]["full_normative_element_universe"]=="not_met","Normative denominator status drift")
    need(stage4["stage64_complete"] is False and stage4["source_frame_processed_fraction"]==1.0,
        "An archived source-coverage gate cannot be upgraded into scientific acceptance")
    need(stage4["source_catalog_sha256"]==PIN_CAT and stage4["source_units"]==233933,"Stage64 catalog scope drift")
    need(h100["all_219619_native_digests_independently_recomputed"] is True and h100["exact_25pct_subset"] is True and
        h100["prior_25_units"]==54905 and h100["full"]["counts"]["completed"]==219619,"Native run receipt mismatch")
    need(t100["full_vs_incremental_equal"] is True and t100["full"]["counts"]["seed"]==14314,"Typed run receipt mismatch")
    s,strata=scope_manifest(read_units(catalog),finite)
    need(stage3["scope"]["units"]==s["25"]["source_units"] and stage3["scope"]["denominator"]==s["100"]["source_units"],"Stage63 scale transition mismatch")
    c=json.loads(current.read_bytes())
    need(c["working-model-registry_sha256"]==LATEST_MODEL and c["archived-group-blockers_sha256"]==LATEST_BLOCKERS
         and c["production_changed"] is False and c["global_representatives_certified"]==0,"Current development snapshot mismatch")
    return dict(schema="stage643-four-scale-source-comparability-preflight/1", scope="legacy pinned finite source unit frame only", catalog_sha256=PIN_CAT,
       legacy_receipt_pins=PIN_META, available_unit_columns_read_only=True, source_identical_catalog_and_preflight=True,
       source_strata_typed=strata, source_subset_ids_strictly_nested=True, source_scales=s,
       legacy_100_raw_source_processing_supported_by_pinned_receipts=True,
       source_role_language_not_guarantee_of_control_language_quality=True,
       stage643_snapshot=INTEGRATION, stage643_scope_separate_from_source_scales=True,
       stage643_development_outcomes={k:c[k] for k in ("archival_groups","documented_scope_count","total_bound_models","working_representatives","global_representatives_certified")},
       stage61_old_provisional_archived_element_replay_excluded=True, stage643_current_overlay_four_separate_runs_replayed=False, normative_denominator=None, normative_100_percent_proven=False,
       independent_labels_accessed=False, new_independent_score=None, production_changed=False, final_acceptance=False)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("repo","catalog","current","out"):p.add_argument("--"+n,type=Path,required=True)
    arg=vars(p.parse_args()); dest=arg.pop("out")
    result=run(**arg)
    dest.write_text(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2)+"\n")
