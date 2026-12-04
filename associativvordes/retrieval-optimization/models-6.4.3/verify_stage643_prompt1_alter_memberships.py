"""Rebind editorial alter-family membership evidence, not models or ranking."""
from argparse import ArgumentParser
import gzip,json
from hashlib import file_digest,sha256
from pathlib import Path
from screen_new_membership_packet import scan
NATIVE="206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1"
BASE="dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1"
CATALOG="328e40fe01297e9b4341af3edf465f5848352aea990884edd384b6dfbee6ccef"
CASES={
    "alterador":("adj",901898,"27a0070f51638e095c5e9bd301fcd4b0e79839758ef24653a8a45b0d1dcc84fd","alterar","que provoca una alteración"),
    "alterable":("adj",903085,"861f1d17c55e7a810db1453dd99f975d8fdca694cb4171fdd554249e0307cf92","alterar","que puede ser cambiado"),
    "alternador":("noun",995523,"15f52a42bfe7c7a4cf188302e470c04e54162a3d79dd02f0ff970b4f72e23158","alternar","generador de corriente alterna"),
    "alternante":("adj",1009749,"5251075c2580dcb8f7916c93b27a0a18252d6f54bc9b6ad83f3251d7e720534b","alternar","que se alterna"),
}
def pin(p,expected):
    with p.open('rb') as f:
        if file_digest(f,"sha256").hexdigest()!=expected:raise ValueError("published evidence edition changed")

def run(base,catalog,stage642,intake,stage643,proposals,native,out):
    for p,h in ((base,BASE),(catalog,CATALOG),(native,NATIVE)):pin(p,h)
    reviewed=scan(base,catalog,stage642,intake,stage643,proposals)
    family="et11:element:alter"
    ready={(q["language"],q["query"],q["word"]) for q in reviewed["provisionally_fresh"]}
    if not {("es",family,w) for w in CASES}<=ready:raise ValueError("a prior decision now precludes this packet")
    with gzip.open(proposals,"rt") as f:
        candidates={r["word"]:r for r in map(json.loads,f) if r["language"]=="es" and r["query"]==family and r["word"] in CASES}
    loci={v[1]:w for w,v in CASES.items()};records=[]
    with gzip.open(native,"rb") as f:
        for i,b in enumerate(f,1):
            if i not in loci:continue
            w=loci[i];pos,idx,h,stem,meaning=CASES[w];r=json.loads(b);sense,=r["senses"]
            if ((r["word"],r["lang_code"],r["pos"],sha256(b).hexdigest())!=(w,"es",pos,h)
                or i!=idx or not sense.get("glosses") or sense.get("form_of") or sense.get("alt_of") or not w.startswith("alter")):
                raise ValueError("wrong archived dictionary reading")
            q,=candidates[w]["candidate_routes"]
            if (q["line"],q["raw_sha256"],q["pin"],q["key"],q["pos"])!=(i,h,NATIVE,["es",stem],pos):
                raise ValueError("exact outcome not grounded in original proposal")
            branch=["alterar","alterare","alter"] if stem=="alterar" else ["alternar","alternare","alternus","alter"]
            witnesses=[f"https://dle.rae.es/{a}" for a in dict.fromkeys((w,stem,*(() if stem=="alterar" else ("alterno",))))]
            records.append(dict(language="es",family="alter",lemma=w,part_of_speech=pos,reading=meaning,native_edition_sha256=NATIVE,
                native_line=i,native_slot=0,native_sha256=h,etymological_branch=branch,editorial_witnesses=witnesses,
                etymological_link_supported=True,unchanged_root="alter",scope="development_documentary_membership_only",
                applied_to_registry=False))
            if len(records)==len(CASES):break
    if len(records)!=len(CASES):raise ValueError("incomplete evidence")
    out.write_text(json.dumps(dict(records=records,intake=reviewed["counts"],applied_to_registry=False,production_changed=False,
        protected_validation_accessed=False,changes_to_frequency=0,changes_to_models=0),ensure_ascii=False,indent=2,sort_keys=True)+"\n")
    print(len(records))
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("base","catalog","stage642","intake","stage643","proposals","native","out"):p.add_argument("--"+n,type=Path,required=True)
    run(**vars(p.parse_args()))
