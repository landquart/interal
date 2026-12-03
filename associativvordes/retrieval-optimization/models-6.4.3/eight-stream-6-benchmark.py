"""Benchmark one shared sweep for planned Latin headword evidence, not proof acceptance."""
import argparse
from hashlib import sha256
import gzip
import json
from pathlib import Path
import statistics
import time
from reopen_classical_model_chains import E,H,LS_PIN,latin


def retrieve(data, keys):
    out={k:[] for k in keys}
    for node in E.finditer(data):
        m=H.search(node[0])
        if m is None:
            continue
        key=latin(m[1].decode("utf-8"))
        if key in out:
            out[key].append((node[1].decode(),sha256(node[0]).hexdigest()))
    return out


def timed(fn):
    t=time.perf_counter()
    r=fn()
    return time.perf_counter()-t,r


def run(source, bundles, expected_plan_sha):
    data=source.read_bytes()
    if sha256(data).hexdigest()!=LS_PIN:
        raise ValueError("Latin edition changed")
    plan=gzip.decompress(bundles.read_bytes())
    if sha256(plan).hexdigest()!=expected_plan_sha:
        raise ValueError("not the pinned development lookup plan")
    keys=sorted({latin(row["lookup"][1]) for g in map(json.loads,plan.splitlines())
                 if g["retrieval_hypotheses_not_formations"] and g["requires_independent_review_for_each_scope"]
                 for row in g["ranked_source_lookups"] if row["lookup"][0]=="la"})
    if not keys:
        raise ValueError("missing development-only targets")
    # Full batch, and repeatable spread across the sorted target census for expensive serial reference.
    census=retrieve(data,set(keys))
    step=max(1,len(keys)//16)
    sample=keys[::step][:16]
    serial_t,serial=timed(lambda: {k:retrieve(data,{k})[k] for k in sample})
    batch_trials=[timed(lambda:retrieve(data,set(sample))) for _ in range(3)]
    if not all(v==serial for _,v in batch_trials) or any(census[k]!=serial[k] for k in sample):
        raise ValueError("batch evidence diverges from original scans")
    batch_t=statistics.median(t for t,_ in batch_trials)
    full_t,all_targets=timed(lambda:retrieve(data,set(keys)))
    if census!=all_targets:
        raise ValueError("full batch is nondeterministic")
    return dict(baseline="one complete scan per Latin heading on the same in-memory source",
                benchmark_scope="lookup pointer extraction only; excludes both dictionary validation and lexical acceptance",
                output_equal_for_benchmark=True,source_sha256=LS_PIN,plan_sha256=expected_plan_sha,
                sample_size=len(sample),serial_seconds=serial_t,batch_median_seconds=batch_t,
                lookup_speedup=serial_t/batch_t,all_latin_targets=len(keys),
                full_batched_seconds=full_t,exact_head_nodes_found=sum(map(len,census.values())),
                exact_head_keys_found=sum(bool(v) for v in census.values()),
                remaining_keys_need_further_research=sum(not v for v in census.values()),
                no_memberships_or_models_decided=True,no_independent_labels_read=True,production_changed=False)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source",type=Path,required=True)
    p.add_argument("--bundles",type=Path,required=True)
    p.add_argument("--plan-sha",required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    result=run(a.source,a.bundles,a.plan_sha)
    a.out.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print(json.dumps(result,sort_keys=True))
