"""Rebind new Spanish form-root documentary candidates without re-opening prior decisions."""
from argparse import ArgumentParser
import gzip
from hashlib import sha256
import json
from pathlib import Path
import xml.etree.ElementTree as ET
from screen_new_membership_packet import scan
from verify_stage643_prompt1_alter_memberships import BASE,CATALOG,NATIVE,pin
from verify_stage643_prompt1_form_memberships import LATIN,FAMILY,RAE

# (POS, exact line, exact record digest, specific lexical slot, proposal head, public root donor, gloss)
CASES={
 "formalidad":("noun",882642,"39f2ffb780d03b1e145600a19456c7a16818501222ae8557c98bdb16ef873a5b",0,"formal","formalis","puntualidad y precisión"),
 "formalismo":("noun",964805,"a495ce6481f591404003879ff0a2ecd499c5d0654321d5ee03a4af507b8fed91",0,"formal","formalis","apego riguroso a métodos formales"),
 "informalidad":("noun",174135,"b43529123c431f2fc253b49ea8c071fce302cf6c8ee9452b48aea0a390ed39a8",0,"informal","formalis","cualidad de lo informal"),
 "informador":("adj",94588,"b61825d4fe496391df4c8c4e388b08be556e34e378a964151df525be0630884a",0,"informar","informator","que comunica una noticia"),
 "uniformizar":("verb",860675,"d3ddc2ed60b9367cf9978251b3dac7c9d98293b42d1ff6315b577603fb67a70c",0,"uniforme","uniformis","dar uniformidad"),
}
LATIN_IDS={"formalis":("n18570","formālis"),"informator":("n23267","informātor"),"informo":("n23273","in-formo"),"uniformis":("n49836","ūnĭ-formis")}
PRIOR_PACKETS=("stage643-prompt1-alter-membership-evidence.json","stage643-prompt1-form-membership-evidence.json")

def run(base,catalog,stage642,intake,stage643,proposals,native,latin,out):
    for p,h in ((base,BASE),(catalog,CATALOG),(native,NATIVE),(latin,LATIN)):
        pin(p,h)
    reviewed=scan(base,catalog,stage642,intake,stage643,proposals)
    ready={(r["language"],r["query"],r["word"]) for r in reviewed["provisionally_fresh"]}
    previous={(r["language"],r["lemma"]) for name in PRIOR_PACKETS
              for r in json.loads((stage643/name).read_text())["records"]}
    if not {("es",FAMILY,w) for w in CASES}<=ready or any(("es",w) in previous for w in CASES):
        raise ValueError("previous decision precludes this packet")
    wanted={v[0]:k for k,v in LATIN_IDS.items()}; latin_nodes={}
    for _,el in ET.iterparse(latin,events=("end",)):
        if el.tag!="entryFree":
            continue
        if el.get("id") in wanted:
            k=wanted[el.get("id")]; ident,orth=LATIN_IDS[k]
            if el.get("key")!=k or el.findtext("orth")!=orth:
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
            w=loci[i]; pos,n,h,j,spanish_branch,latin_head,meaning=CASES[w]
            r=json.loads(b); sense=r["senses"][j]
            q,=[q for q in candidates[w]["candidate_routes"] if q["pos"]==pos]
            if ((r["word"],r["lang_code"],r["pos"],i,sha256(b).hexdigest())!=(w,"es",pos,n,h)
                or not sense.get("glosses") or sense.get("form_of") or sense.get("alt_of")
                or (q["line"],q["raw_sha256"],q["pin"],q["key"])!=(n,h,NATIVE,["es",spanish_branch])
                or w.count("form")!=1):
                raise ValueError("exact article or immutable proposal changed")
            editorial=dict.fromkeys((w,spanish_branch,"formal" if spanish_branch=="informal" else spanish_branch,"forma"))
            witnesses=[latin_nodes[latin_head]]
            if latin_head=="informator":
                witnesses.append(latin_nodes["informo"])
            rows.append(dict(language="es",family="form",lemma=w,part_of_speech=pos,reading=meaning,native_edition_sha256=NATIVE,
                native_line=n,native_slot=j,native_sha256=h,spanish_proposal_head_not_necessarily_direct_ancestor=spanish_branch,
                latin_witnesses=witnesses,editorial_witnesses=[RAE+a for a in editorial],unchanged_root="form",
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
