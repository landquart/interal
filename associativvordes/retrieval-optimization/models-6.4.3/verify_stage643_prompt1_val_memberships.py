"""Rebind five fresh Spanish val- documentary member candidates, not an index edit."""
from argparse import ArgumentParser
import gzip
from hashlib import sha256
import json
from pathlib import Path
import xml.etree.ElementTree as ET
from screen_new_membership_packet import scan
from verify_stage643_prompt1_alter_memberships import BASE,CATALOG,NATIVE,pin
from verify_stage643_prompt1_form_memberships import LATIN,RAE
from verify_stage643_prompt1_form_additional_memberships import PRIOR_PACKETS
FAMILY="et11:element:val"
CASES={
 "valedero":("adj",1005967,"68de44cbc2f0ff1ec66c311e57252c9f523621bdecf7f5213a89c435eec1d64e",0,"valer",[],"válido o subsistente"),
 "valedor":("noun",1009629,"697cec4073ce5e75b23a71a8f4d8970d20bf391d0297f6027891d520e8a263be",0,"valer",[],"persona protectora"),
 "valeroso":("adj",138008,"be1d3f5639ca1e1f51726e39b57d819a6d858005af7e2abf638f08709afc6fe3",0,"valer",[],"que muestra valentía"),
 "valorar":("verb",149133,"ec32a4ed59c9bcf79a2106916a79c2cca0bf629b09834c50b1908c1a72be90ee",0,"valor",[],"reconocer el valor o mérito"),
 "valorización":("noun",149199,"94400ec2e38adbe994a9cb674ed9a5ad977319d5b9d43aa68bbd4346cf09e2ae",0,"valorizar",["valor"],"acción de valorizar"),
}
LATIN_IDS={"valeo":("n50122","vălĕo"),"valor":("n50148","vălor")}
ALREADY=(*PRIOR_PACKETS,"stage643-prompt1-form-additional-memberships.json")

def run(base,catalog,stage642,intake,stage643,proposals,native,latin,out):
    for p,h in ((base,BASE),(catalog,CATALOG),(native,NATIVE),(latin,LATIN)):
        pin(p,h)
    reviewed=scan(base,catalog,stage642,intake,stage643,proposals)
    ready={(r["language"],r["query"],r["word"]) for r in reviewed["provisionally_fresh"]}
    previous={(r["language"],r["lemma"]) for name in ALREADY for r in json.loads((stage643/name).read_text())["records"]}
    if not {("es",FAMILY,w) for w in CASES}<=ready or any(("es",w) in previous for w in CASES):
        raise ValueError("previous decision precludes this packet")
    wanted={v[0]:k for k,v in LATIN_IDS.items()}; latin_nodes={}
    for _,el in ET.iterparse(latin,events=("end",)):
        if el.tag!="entryFree":
            continue
        if el.get("id") in wanted:
            k=wanted[el.get("id")]; ident,orth=LATIN_IDS[k]
            if el.get("key")!=k or el.findtext("orth")!=orth or (k=="valor" and el.findtext("etym")!="valeo"):
                raise ValueError("unexpected Latin heading")
            latin_nodes[k]=dict(edition_sha256=LATIN,entry_id=ident,head=k)
        if len(latin_nodes)==len(wanted):
            break
        el.clear()
    if set(latin_nodes)!=set(LATIN_IDS):
        raise ValueError("missing exact Lewis--Short node")
    with gzip.open(proposals,"rt") as f:
        candidates={r["word"]:r for r in map(json.loads,f) if r["language"]=="es" and r["query"]==FAMILY and r["word"] in CASES}
    loci={v[1]:w for w,v in CASES.items()}; rows=[]
    with gzip.open(native,"rb") as f:
        for i,b in enumerate(f,1):
            if i not in loci:
                continue
            w=loci[i]; pos,n,h,j,spanish_branch,extra,meaning=CASES[w]
            r=json.loads(b); sense=r["senses"][j]
            q,=[q for q in candidates[w]["candidate_routes"] if q["pos"]==pos]
            if ((r["word"],r["lang_code"],r["pos"],i,sha256(b).hexdigest())!=(w,"es",pos,n,h)
                or not sense.get("glosses") or sense.get("form_of") or sense.get("alt_of")
                or (q["line"],q["raw_sha256"],q["pin"],q["key"])!=(n,h,NATIVE,["es",spanish_branch])
                or not w.startswith("val")):
                raise ValueError("exact article or immutable proposal changed: "+w)
            editorial=dict.fromkeys((w,spanish_branch,*extra,"valer"))
            witnesses=[latin_nodes["valeo"]]
            if spanish_branch!="valer":
                witnesses=[latin_nodes["valor"],*witnesses]
            rows.append(dict(language="es",family="val",lemma=w,part_of_speech=pos,reading=meaning,native_edition_sha256=NATIVE,
                native_line=n,native_slot=j,native_sha256=h,spanish_proposal_head=spanish_branch,
                latin_witnesses=witnesses,editorial_witnesses=[RAE+a for a in editorial],unchanged_root="val",
                etymological_link_supported=True,scope="development_documentary_membership_only",applied_to_registry=False))
            if len(rows)==len(CASES):
                break
    if len(rows)!=len(CASES):
        raise ValueError("incomplete evidence")
    out.write_text(json.dumps(dict(records=sorted(rows,key=lambda a:a["lemma"]),intake=reviewed["counts"],
        prior_independent_packet_excluded_from_batch=len(previous),applied_to_registry=False,production_changed=False,
        protected_validation_accessed=False,changes_to_frequency=0,changes_to_models=0),ensure_ascii=False,indent=2,sort_keys=True)+"\n")
    print(len(rows))

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("base","catalog","stage642","intake","stage643","proposals","native","latin","out"):
        p.add_argument("--"+n,type=Path,required=True)
    run(**vars(p.parse_args()))
