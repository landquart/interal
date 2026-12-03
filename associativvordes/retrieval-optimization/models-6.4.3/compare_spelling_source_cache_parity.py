"""Run uncached/cold/warm variants and require exact output bytes."""
from argparse import ArgumentParser
from collections import defaultdict
import contextlib
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import gzip,io,json,time
from bound_reverse_documentary_neighbors import go

def run(work,repo,cache):
    # Historical saved expanded outputs were computed from the signed full
    # reverse union; replay the same candidate relation, not the bound files.
    r=json.loads((work/"expanded-documentary-model-search-receipt.json").read_text())
    data=(work/"expanded-documentary-model-search.jsonl.gz").read_bytes()
    if sha256(gzip.decompress(data)).hexdigest()!=r["output_sha256"]:
        raise ValueError("documented graph input drifted")
    with TemporaryDirectory(prefix="interal643-parity-source-cache-") as td:
        dr=Path(td)
        (dr/"all-documented-model-reverse-neighbors.jsonl.gz").write_bytes(data)
        (dr/"all-documented-model-reverse-neighbors-receipt.json").write_text(json.dumps(r))
        (dr/"model-frequency-frontier-priorities.jsonl.gz").write_bytes((work/"model-frequency-frontier-priorities.jsonl.gz").read_bytes())
        runs=[];hashes=set()
        for label,store in (("uncached",None),("build_cache_or_reuse",cache),("warm",cache)):
            begin=time.monotonic()
            buf=io.StringIO()
            with contextlib.redirect_stdout(buf):go(dr,repo,store)
            takes=time.monotonic()-begin
            x=gzip.decompress((dr/"outside-model-neighbor-spelling-bounds.jsonl.gz").read_bytes())
            receipt=json.loads((dr/"outside-model-neighbor-spelling-bounds-receipt.json").read_text())
            d=sha256(x).hexdigest();hashes.add(d)
            lines=buf.getvalue().splitlines()
            runs.append(dict(mode=label,wall_seconds=round(takes,3),exact_output_uncompressed_sha256=d,
                outside_records=receipt["outside_archival_candidate_rows"],locked_source_rows=receipt["source_rows_read"],
                cache_hits=sum(line.startswith("pinned_spelling_cache_hit") and line.endswith(" True") for line in lines),
                cache_bytes=sum(p.stat().st_size for p in cache.glob("*.sqlite"))))
            print(runs[-1],flush=True)
        if len(hashes)!=1:raise ValueError("indexed spelling data differs from full original replay")
        if runs[-1]["cache_hits"]!=23:raise ValueError("warm run did not observe all 23 locked source cache hits")
        result=dict(expanded_source_union_sha256=r["output_sha256"],runs=runs,verified_exact_parity=True,
          byte_identical_to_full_pinned_source_replay=True,exploration_local_cache_not_published=True,production_changed=False)
        (work/"stage643-pinned-frequency-source-cache-parity-receipt.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
if __name__=="__main__":
    a=ArgumentParser(description=__doc__)
    for n in ("work","repo","cache"):a.add_argument("--"+n,type=Path,required=True)
    r=a.parse_args();run(r.work,r.repo,r.cache)
