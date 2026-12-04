"""Rebind four new Spanish form-family adjective records to exact editorial witnesses."""
from argparse import ArgumentParser
import gzip
from hashlib import sha256
import json
from pathlib import Path
import xml.etree.ElementTree as ET
from screen_new_membership_packet import scan
from verify_stage643_prompt1_alter_memberships import BASE, CATALOG, NATIVE, pin

LATIN = "933ba8fde0ef06823f69a130c95ba6f345ece3cb1603514b17972d1edd421d32"
FAMILY = "et11:element:form"
CASES = {
    "deformable": (503168, "528e9ee2d1aa57eb356b88299a6ae907994a0d1386523ba0974ff64b350a7071", "deformar", "capaz de deformarse"),
    "deformador": (958863, "7bfacddaf47f3b42e208598cd53c9da9a51ba04cc506cd1cc1fadf315518abdd", "deformar", "que causa deformación"),
    "transformable": (912249, "8c195093ea17705afbf6d79109bfc51b09cabe1bad1af2da4516e4ebe92aef0e", "transformar", "capaz de transformarse"),
    "transformador": (37642, "041d7dacdaace428930548e8da316a376f0a9ab0a469973b813e3f33e29548b8", "transformar", "que produce un cambio"),
}
LATIN_HEADS = {"deformar": ("deformo2", "n12733", "dē-formo"), "transformar": ("transformo", "n48788", "trans-formo")}
RAE = "https://dle.rae.es/"

def run(base,catalog,stage642,intake,stage643,proposals,native,latin,out):
    for p,h in ((base,BASE),(catalog,CATALOG),(native,NATIVE),(latin,LATIN)):
        pin(p,h)
    reviewed=scan(base,catalog,stage642,intake,stage643,proposals)
    ready={(r["language"],r["query"],r["word"]) for r in reviewed["provisionally_fresh"]}
    previous=json.loads((stage643/"stage643-prompt1-alter-membership-evidence.json").read_text())
    previously_documented={(r["language"],r["lemma"]) for r in previous["records"]}
    if not {("es",FAMILY,w) for w in CASES}<=ready or any(("es",w) in previously_documented for w in CASES):
        raise ValueError("a prior decision now precludes this packet")
    wanted={v[1]:k for k,v in LATIN_HEADS.items()}
    lat={}
    for _,el in ET.iterparse(latin,events=("end",)):
        if el.tag!="entryFree":
            continue
        if el.get("id") in wanted:
            k=wanted[el.get("id")]
            head,ident,orth=LATIN_HEADS[k]
            if el.get("key")!=head or el.findtext("orth")!=orth:
                raise ValueError("Latin source no longer matches pinned scope")
            lat[k]={"edition_sha256":LATIN,"entry_id":ident,"head":head,"marked_root":"form"}
        if len(lat)==len(wanted):
            break
        el.clear()
    if set(lat)!=set(LATIN_HEADS):
        raise ValueError("missing exact Latin entries")
    with gzip.open(proposals,"rt") as f:
        candidates={r["word"]:r for r in map(json.loads,f) if r["language"]=="es" and r["query"]==FAMILY and r["word"] in CASES}
    loci={v[0]:w for w,v in CASES.items()}; records=[]
    with gzip.open(native,"rb") as f:
        for i,b in enumerate(f,1):
            if i not in loci:
                continue
            w=loci[i]; idx,h,stem,meaning=CASES[w]; r=json.loads(b); sense,=r["senses"]
            if ((r["word"],r["lang_code"],r["pos"],sha256(b).hexdigest())!=(w,"es","adj",h)
                  or i!=idx or not sense.get("glosses") or sense.get("form_of") or sense.get("alt_of")
                  or w.split("form") not in (["de","able"],["de","ador"],["trans","able"],["trans","ador"])):
                raise ValueError("wrong archived dictionary reading")
            q,=[q for q in candidates[w]["candidate_routes"] if q["pos"]=="adj"]
            if (q["line"],q["raw_sha256"],q["pin"],q["key"])!=(i,h,NATIVE,["es",stem]):
                raise ValueError("exact outcome not grounded in original proposal")
            records.append(dict(language="es",family="form",lemma=w,part_of_speech="adj",reading=meaning,native_edition_sha256=NATIVE,
                native_line=i,native_slot=0,native_sha256=h,spanish_base=stem,latin_witness=lat[stem],
                editorial_witnesses=[RAE+w,RAE+stem,RAE+"forma"],etymological_link_supported=True,unchanged_root="form",
                scope="development_documentary_membership_only",applied_to_registry=False))
            if len(records)==len(CASES):
                break
    if len(records)!=len(CASES):
        raise ValueError("incomplete evidence")
    out.write_text(json.dumps(dict(records=sorted(records,key=lambda r:r["lemma"]),intake=reviewed["counts"],
        prior_independent_packet_excluded_from_batch=len(previous["records"]),applied_to_registry=False,
        production_changed=False,protected_validation_accessed=False,changes_to_frequency=0,changes_to_models=0),
        ensure_ascii=False,indent=2,sort_keys=True)+"\n")
    print(len(records))

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("base","catalog","stage642","intake","stage643","proposals","native","latin","out"):
        p.add_argument("--"+n,type=Path,required=True)
    run(**vars(p.parse_args()))
