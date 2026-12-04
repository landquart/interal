"""Rebind five fresh Spanish loc- and sal- documentary member candidates, not an index edit."""
from argparse import ArgumentParser
import gzip
from hashlib import sha256
import json
from unicodedata import normalize
from pathlib import Path
import xml.etree.ElementTree as ET
from screen_new_membership_packet import scan
from verify_stage643_prompt1_alter_memberships import BASE,CATALOG,NATIVE,pin
from verify_stage643_prompt1_form_memberships import LATIN,RAE
from verify_stage643_prompt1_form_additional_memberships import PRIOR_PACKETS
CASES={
    "localismo": ("noun",4349,"72cc10f6ee6f9ff8359575091ea063fc628a783661b960b944d0b626d13d00e9",1,"local",[],"preferencia por lo local","localis"),
    "localizable": ("adj",105577,"82deb215602a22bb096394527accb285e70f1d106636b99e49d2bd4102d0820d",0,"localizar",["local"],"que se puede localizar","localis"),
    "salador": ("adj",8484,"7ab9a3bb135508f9cda0e3fb2baacd3ff214d8099e66a325c759b0f77f63e94f",0,"salar",["sal"],"que sala","sal"),
    "desalación": ("noun",95810,"01a6ac06d49ba7c39e49b64b3eb293550c62cd72e41d79644007df0a9296962c",0,"desalar",["sal"],"acción o efecto de quitar la sal","sal"),
    "saladero": ("noun",994741,"1400ae89188472766e00c17d3841cae5b300c80a78406c6bce8916d84aeca372",0,"salar",["sal"],"establecimiento para salar carne","sal"),
}
LATIN_IDS={"sal":("n42285","sal"),"localis":("n26878","lŏcālis"),"locus":("n26903","lŏcus")}
ROOT={w:"sal" if case[-1]=="sal" else "loc" for w,case in CASES.items()}
FAMILY={w:"et11:element:"+root for w,root in ROOT.items()}
ALREADY=(*PRIOR_PACKETS,"stage643-prompt1-form-additional-memberships.json","stage643-prompt1-val-memberships.json","stage643-prompt1-viv-memberships.json","stage643-prompt1-ten-memberships.json","stage643-prompt1-anim-memberships.json")

def run(base,catalog,stage642,intake,stage643,proposals,native,latin,out):
    for p,h in ((base,BASE),(catalog,CATALOG),(native,NATIVE),(latin,LATIN)):
        pin(p,h)
    reviewed=scan(base,catalog,stage642,intake,stage643,proposals)
    ready={(r["language"],r["query"],r["word"]) for r in reviewed["provisionally_fresh"]}
    previous={(r["language"],r["lemma"]) for name in ALREADY for r in json.loads((stage643/name).read_text())["records"]}
    if not {("es",FAMILY[w],w) for w in CASES}<=ready or any(("es",w) in previous for w in CASES):
        raise ValueError("previous decision precludes this packet")
    wanted={v[0]:k for k,v in LATIN_IDS.items()}; latin_nodes={}
    for _,el in ET.iterparse(latin,events=("end",)):
        if el.tag!="entryFree":
            continue
        if el.get("id") in wanted:
            k=wanted[el.get("id")]; ident,orth=LATIN_IDS[k]
            if el.get("key")!=k or el.findtext("orth")!=orth or (k=="localis" and "locus" not in (el.findtext(".//etym") or "")):
                raise ValueError("unexpected Latin heading")
            latin_nodes[k]=dict(edition_sha256=LATIN,entry_id=ident,head=k)
        if len(latin_nodes)==len(wanted):
            break
        el.clear()
    if set(latin_nodes)!=set(LATIN_IDS):
        raise ValueError("missing exact Lewis--Short node")
    with gzip.open(proposals,"rt") as f:
        candidates={r["word"]:r for r in map(json.loads,f) if r["language"]=="es" and r["word"] in CASES and r["query"]==FAMILY[r["word"]]}
    loci={v[1]:w for w,v in CASES.items()}; rows=[]
    with gzip.open(native,"rb") as f:
        for i,b in enumerate(f,1):
            if i not in loci:
                continue
            w=loci[i]; pos,n,h,j,spanish_branch,extra,meaning,ancestor=CASES[w]
            r=json.loads(b); sense=r["senses"][j]
            q,=[q for q in candidates[w]["candidate_routes"] if q["pos"]==pos]
            if ((r["word"],r["lang_code"],r["pos"],i,sha256(b).hexdigest())!=(w,"es",pos,n,h)
                or not sense.get("glosses") or sense.get("form_of") or sense.get("alt_of")
                or (q["line"],q["raw_sha256"],q["pin"],q["key"])!=(n,h,NATIVE,["es",spanish_branch])
                or normalize("NFD",w).replace("\u0301","").count(ROOT[w])!=1):
                raise ValueError("exact article or immutable proposal changed: "+w)
            editorial=dict.fromkeys((w,spanish_branch,*extra))
            witnesses=[latin_nodes[a] for a in dict.fromkeys((ancestor, "locus" if ROOT[w]=="loc" else "sal"))]
            rows.append(dict(language="es",family=ROOT[w],lemma=w,part_of_speech=pos,reading=meaning,native_edition_sha256=NATIVE,
                native_line=n,native_slot=j,native_sha256=h,spanish_proposal_head=spanish_branch,
                latin_witnesses=witnesses,editorial_witnesses=[RAE+a for a in editorial],unchanged_root=ROOT[w],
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
