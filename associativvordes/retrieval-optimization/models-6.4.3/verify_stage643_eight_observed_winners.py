"""Audit each captured competitor of the exact 05:29 eight; never certify global winners."""
import argparse, base64, gzip, hashlib, json, pathlib, re, shlex, struct, sys
from unittest.mock import patch
from collections import Counter
HEAD="9f9512e8a3c62bbc836ff5268798a9fd9f7a188b"
REG="af88a7f29ddc41ee3f802f4b60a1c339ba2d415b10e2b41068c1da0f2ad19d04"
CAP="0739948f87084e1e8d402125f4eba303794ff8ef5b3f57f1d3bbf9f9148c1abb"
RANK="e40aedb0bf5a93065ce16ac7902d84f0312c0a2be08245be6a3192d5f947425e"
PRI="508754e65da4de3747dd5faa22bc4f820bd404b485af03651f5dfee5b4c6790b"
ALLOW={"exact_confirmed_archive_scope","prior_owner_working_scope","owner_accepted"}
BOUND={"ceiling_strictly_below_verified_frequency_floor","reconciled_POS_ceiling_strictly_below_verified_frequency_floor"}
STRICT="strict_dominance_within_captured_frontier"
def ck(ok,msg):
    if not ok: raise ValueError(msg)
def sha(b): return hashlib.sha256(b).hexdigest()
def jsonf(p): return json.loads(p.read_bytes())
def rows(p,pin):
    b=gzip.decompress(p.read_bytes()); ck(sha(b)==pin,"source pin "+p.name)
    return list(map(json.loads,b.splitlines()))
def idx(arr,k):
    d={x[k]:x for x in arr}; ck(len(d)==len(arr),"duplicate "+k); return d
def strictly_below(ceil,floor): return isinstance(ceil,(float,int)) and 0<=ceil<floor<=100
def proof_archive(k,i,q,why,freq,caps,raw,prior,floor,structural):
    if why in structural:
        return {"method":"pinned_archive_structural_exclusion","category":why}
    if q and (q.get("owner_derivative_rank_exclusion") or q.get("role")=="base" or q["authority"] in {"owner_excluded","prior_owner_excluded_or_transferred"}):
        return {"method":"current_reviewed_scope_not_eligible","authority":q["authority"],"role":q.get("role")}
    if q and q.get("documented_model") and q["documented_model"]!=k and q["authority"] in ALLOW:
        return {"method":"exact_other_first_model","other_model":q["documented_model"],"authority":q["authority"],"source":q.get("source",{}).get("publisher")}
    if why=="proven_other_first_model" and (not q or q.get("documented_model")!=k):
        return {"method":"pinned_archive_other_first_model"}
    f=freq.get(i,q.get("frequency_F") if q else None)
    a=[f[1] if f is not None else 100,caps.get(i,q.get("spelling_upper_F",100) if q else 100),raw.get(i,100)]
    hi=min(a)
    if strictly_below(hi,floor):
        return {"method":"strict_independent_upper_bound","upper_F":hi,"upper_sources":{"lexical_interval":a[0],"verified_project_cap":a[1],"frozen_development_spelling":a[2]}}
    if why in BOUND and floor>=prior["verified_positive_F_floor"]:
        return {"method":"pinned_strict_bound_inherited","previous_verified_floor":prior["verified_positive_F_floor"],"category":why}
    raise ValueError("unresolved archive competitor "+i)
def proof_outside(k,x,floor):
    if x["documented_separate_model"] and x["documented_separate_model"]!=k:
        return {"method":"exact_other_first_model","other_model":x["documented_separate_model"]}
    if x["every_observed_reading_is_excluded_from_this_model_only"] or x["every_observed_reading_is_grammatical_or_owner_excluded"]:
        return {"method":"documented_exclusion_within_observed_readings"}
    f=x["exact_source_consolidated_F"]
    hi=f[1] if f is not None else x["highest_observed_ceiling"]
    ck(strictly_below(hi,floor),"outside challenger not strictly dominated")
    return {"method":"strict_independent_upper_bound","upper_F":hi,"source":"outside_exact_interval" if f is not None else "outside_published_spelling_ceiling"}
def replay_flags(w):
    # Reconstruct the frozen shell wrapper set as data; do not execute shells here.
    flags={}
    for path in ["0529","0459","0429"]:
        lines=shlex.split((w/f"replay_stage643_parallel_{path}.sh").read_text().replace("\\\n"," "),comments=True)
        for i,k in enumerate(lines):
            if k.startswith(("--reviewed-","--eight-")):
                flags.setdefault(k,[]).append(w/lines[i+1])
    # Base options precede the successive append packets, as in the actual wrappers.
    for key in ("--reviewed-model-packet","--reviewed-frequency-packet"):
        ordered=[]
        for path in ("0429","0459","0529"):
            ls=shlex.split((w/f"replay_stage643_parallel_{path}.sh").read_text().replace("\\\n"," "),comments=True)
            ordered.extend(w/ls[i+1] for i,k in enumerate(ls) if k==key)
        flags[key]=ordered
    ck(len(flags["--reviewed-model-packet"])==28 and len(flags["--reviewed-frequency-packet"])==16,"replay packet list mismatch")
    return flags
def run(w,replay,base):
    sys.path.insert(0,str(w)); import apply_stage643_directed_formation_delta as experiment
    from select_stage643_observed_representatives import SAFE
    gate=jsonf(w/"stage643-independent-validation-metadata-preflight.json")
    ck(not gate["approved_frozen_external_gate"] and gate["none_of_candidate_or_rating_files_opened"],"independent labels gate must be closed")
    receipt=jsonf(w/"stage643-parallel-0529-integration-receipt.json")
    wanted=receipt["new_finite_strict_winners"]; ck(len(wanted)==8,"record count")
    observed=idx(rows(replay/"working-model-registry.jsonl.gz",REG),"model")
    rank=idx(rows(w/"cross-source-model-frontier-ranking.jsonl.gz",RANK),"model")
    pri=idx(rows(w/"model-frequency-frontier-priorities.jsonl.gz",PRI),"model")
    p=jsonf(w/"stage643-development-spelling-caps-20261204.json")
    raw=gzip.decompress(base64.b64decode("".join(p["gzip_base64_chunks"]),validate=True))
    ck(sha(raw)==CAP and len(raw)==8*13241,"spelling cap source")
    rawcaps={f"et11:membership:{n}":v for n,(v,) in enumerate(struct.iter_unpack("<d",raw)) if v>=0}
    p=jsonf(w/"stage643-selected-working-representatives-20261203.json")
    newer=jsonf(w/"stage643-parallel-recovery-checkpoint-20261203.json")["conditional_comparisons"]
    links=jsonf(w/"membership-documentary-links-20261203.json")
    binding=jsonf(w/"native-membership-binding-resolution-20261203.json")["records"]
    owner=jsonf(w/"membership-manual-decisions-20261203.json")
    v,b=p["newer_scope_controls"]
    structural=SAFE-BOUND-{"proven_other_first_model"}
    result=[]
    actual=experiment.current_competition_report
    def audit_inputs(w,models,reviewed,frequencies,caps,base=None):
        for k,chosen in sorted(wanted.items()):
            o=observed[k]; expected=o["current_observed_frontier"]; rep=o["working_representative"]
            f,lang=o["family"],o["language"]; floor=rep["F"][0]
            ck(rep["scope"]==chosen and expected["status"]==STRICT and not o["global_representative_certified"],"wrong pinned incumbent")
            pp=pri[k]; rr=rank[k]
            archive={}
            def add(i,word,why):
                if i==chosen:return
                ck(i not in archive,"duplicate archived rival")
                q=reviewed.get(i)
                ck(not q or (q["family"],q["language"],q["word"])==(f,lang,word),"archive reading identity mismatched")
                archive[i]={"scope":i,"word":word,"previous_reason":why,**proof_archive(k,i,q,why,frequencies,caps,rawcaps,pp,floor,structural)}
            ids=set()
            for why,candidates in pp["frontier_candidates_by_reason"].items():
                for i,word in candidates:
                    ck(i not in ids,"duplicate captured archived rival"); ids.add(i); add(i,word,why)
            ck(len(ids)==pp["archived_family_language_count"],"archive census mismatch")
            for i,q in reviewed.items():
                if i not in ids and (q["family"],q["language"])==(f,lang):
                    add(i,q["word"],"current_extra_scope")
            ck(len(archive)==expected["archive_comparisons"],"archive comparison census")
            ck(not rr["untriaged_potentially_competitive_outside_spellings"],"untriaged outside spelling")
            outside=[{"word":x.get("word",x.get("key")),**proof_outside(k,x,floor)} for x in rr["observed_outside_candidates"]]
            ck(len(outside)==expected["outside_compared"] and len(outside)>0,"outside comparison census")
            controls=[]
            for x in newer:
                if x["model"]!=k:continue
                if strictly_below(x["spelling_upper_F"],floor):
                    reason="strict_bound"
                elif x["incumbent_spelling"] and x["word"]==rep["word"]:
                    reason="same_incumbent_spelling"
                elif k==v["model"] and x["word"]==v["word"]:
                    reason="pinned_newer_scope_control"
                else:raise ValueError("uncontrolled newer competitor")
                controls.append({"word":x["word"],"upper_F":x["spelling_upper_F"],"method":reason})
            for x in links:
                if (x["family"],x["language"])!=(f.split(":")[-1],lang) or x["documentary_verdict"]!="support":continue
                ck((k==v["model"] and x["word"]==v["word"] and x["reading"] in v["readings"]) or any(y["word"]==x["word"] for y in controls),"uncontrolled newer documentary link")
            for x in binding:
                if (x["family"],x["language"])!=(f,lang):continue
                ck(k==b["model"] and x["word"]==b["word"] and x["normalized_form"]==b["normalized_form"],"uncontrolled newer lexical binding")
            for x in owner:
                if (x.get("family"),x["language"])==(f.split(":")[-1],lang):
                    ck(rep["word"] not in x["words"] and x.get("verdict")=="exclude","uncontrolled newer owner review")
            result.append({"model":k,"winner":rep,"archive":[archive[i] for i in sorted(archive)],"outside":outside,
                           "newer_controlled_spellings":controls,"global_inventory_proved":False})
        regs=actual(w,models,reviewed,frequencies,caps,base)
        ck(all(x==observed[x["model"]]["current_observed_frontier"] for x in regs if x["model"] in wanted),"same inputs do not replay published comparisons")
        return regs
    z=replay_flags(w)
    with patch.object(experiment,"current_competition_report",audit_inputs):
        experiment.derive(w,base=base,
            eight_overlay=z["--eight-overlay"][0],eight_frequency=z["--eight-frequency"][0],
            eight_en_es_it=z["--eight-en-es-it"][0],eight_en_it_frequency=z["--eight-en-it-frequency"][0],
            reviewed_model_packets=z["--reviewed-model-packet"],reviewed_frequency_packets=z["--reviewed-frequency-packet"])
    ck(len(result)==8,"frozen audit not completed")
    totals={k:dict(sorted(Counter(x["method"] for q in result for x in q[k]).items())) for k in ("archive","outside","newer_controlled_spellings")}
    return {"schema":"stage643-eight-observed-winners/1","snapshot":HEAD,"registry_sha256":REG,
            "model_count":len(result),"proof_counts":totals,
            "global_representatives_certified":0,"protected_labels_read":False,"production_changed":False,"records":result,
            "limitation":"Only captured archived/outside/newer rivals; no unobserved-search closure or independent acceptance."}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("work","replay","base","out"):p.add_argument("--"+n,type=pathlib.Path,required=True)
    a=p.parse_args(); r=run(a.work.resolve(),a.replay.resolve(),a.base.resolve())
    raw=(json.dumps(r,sort_keys=True,ensure_ascii=False,indent=2)+"\n").encode()
    a.out.write_bytes(gzip.compress(raw,mtime=0) if a.out.suffix==".gz" else raw)
    print(len(r["records"]),sum(len(x["archive"]) for x in r["records"]),sum(len(x["outside"]) for x in r["records"]))
