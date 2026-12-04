"""Rebind four fresh Spanish regul-, flex-, and neg- documentary member candidates, not an index edit."""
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
    "regularizar": ("verb",860608,"aed3d3e9120ab9334a46c58b6bca354598f7845234cf8c7638677a93f4a879e3",0,"regular",[],"ajustar a la regla o poner en orden","regularis"),
    "irregularmente": ("adv",88453,"a2aa02b6f175229223695e14a3d5e8519ec9f6e5bc1c8b7c28483979a2e3894b",0,"irregular",[],"de manera irregular","regularis"),
    "flexor": ("adj",988465,"941cce7a6545695277d79ae1b949baaeef6a0c24db1d78d88f2bbf9fdfad4f5e",0,"flexión",[],"que dobla mediante flexión","flexus2"),
    "negable": ("adj",107329,"7a643e2c4f74eea233f517550a9f353a83b25ae9f7c15e0c34fbed63348c444e",0,"negar",[],"que se puede negar","nego"),
}
LATIN_IDS={"regula":("n40921","rēgŭla"),"regularis":("n40922","rēgŭlāris"),"flecto":("n18352","flecto"),"flexus2":("n18375","flexus"),"nego":("n30681","nĕgo")}
PARENTS={"regularis":"regula", "flexus2":"flecto"}
ROOT={w:{"regularis":"regul","flexus2":"flex","nego":"neg"}[case[-1]] for w,case in CASES.items()}
FAMILY={w:"et11:element:"+root for w,root in ROOT.items()}
ALREADY=(*PRIOR_PACKETS,"stage643-prompt1-form-additional-memberships.json","stage643-prompt1-val-memberships.json","stage643-prompt1-viv-memberships.json","stage643-prompt1-ten-memberships.json","stage643-prompt1-anim-memberships.json","stage643-prompt1-loc-sal-memberships.json")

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
            if el.get("key")!=k or el.findtext("orth")!=orth or (k in PARENTS and PARENTS[k] not in (el.findtext(".//etym") or "")):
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
            editorial=dict.fromkeys((w,*(() if w=="flexor" else (spanish_branch,)),*extra))
            witnesses=[latin_nodes[a] for a in dict.fromkeys((ancestor, PARENTS.get(ancestor,ancestor)))]
            rows.append(dict(language="es",family=ROOT[w],lemma=w,part_of_speech=pos,reading=meaning,native_edition_sha256=NATIVE,
                native_line=n,native_slot=j,native_sha256=h,spanish_proposal_head=spanish_branch,
                diagnostic_nonbinding_proposal_route=(w=="flexor"),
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
