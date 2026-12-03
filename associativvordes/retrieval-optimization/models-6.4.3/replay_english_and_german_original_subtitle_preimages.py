"""Independently replay approved English/German historical lookup preimages."""
from argparse import ArgumentParser
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from collections import defaultdict
import json
from inventory_model_frequency_scopes import digest,dump
from verify_english_gcide_first_models import load
import reconstruct_hermit_lookup_pipeline as hermit
def go(w,pkg,wheel,src,repo):
    anchors=defaultdict(set)
    for r in load(w,"integrated-model-scope-evidence","scope_sha256"):
        if r["language"] in {"en","de"} and r["documented_model"]:
            anchors[r["language"]].update({r["word"],r["word"].lower()})
    for l,x in anchors.items():hermit.TRACK.setdefault(l,set()).update(x)
    reference=json.loads((w/"subtitle-raw-surface-audit-receipt.json").read_text())["public_sources"]
    cases=[("en","2016"),("en","2018"),("de","2018")]
    raw=[]
    with ProcessPoolExecutor(max_workers=2) as e:
        for z in [e.submit(hermit.go,l,y,pkg,wheel,src,repo,reference[y+"-"+l]) for l,y in cases]:
            q=z.result();raw.append(q)
            print("original",q["language"],q["edition"],q["byte_identical_uncleaned"],q["original_actual_denominator"],flush=True)
    r=dict(full_corpus_sources=len(raw),exact_historical_lookup_reproductions=sum(i["byte_identical_uncleaned"] for i in raw),
           direct_apportionment_to_lexemes_or_senses=False,approved_source_configuration_unchanged=True,
           original_package_sha256=digest(pkg),production_changed=False,
           output_sha256=dump(w/"english-german-historical-subtitle-preimages.jsonl.gz",raw))
    (w/"english-german-historical-subtitle-preimages-receipt.json").write_text(json.dumps(r,sort_keys=True,indent=2)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","pkg","wheel","src","repo"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args();go(a.work,a.pkg,a.wheel,a.src,a.repo)
