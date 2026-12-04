"""Rebind five fresh Spanish ten- documentary member candidates, not an index edit."""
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
FAMILY="et11:element:ten"
CASES={'detenimiento': ('noun', 920968, '956499d4b31142522797dd94b575589e05472d013672b3c16c94b4f05bae2b8b', 1, 'detener', [], 'esmero o pausa cuidadosa', 'detineo'), 'retenimiento': ('noun', 95348, 'f8c5cad272542651b1ffaa4c01b4cdc0e054600d40b87c9dbfe0fc7d42a71261', 0, 'retener', [], 'efecto de retener', 'retineo'), 'sostenedor': ('adj', 109720, '7f981b3affcb2a02b6e625c6b60d0e77a416cf8841f41fbcc5006b8d44638d26', 0, 'sostener', [], 'que sostiene', 'sustineo'), 'sostenimiento': ('noun', 95844, '412f1015aa47220087f4327c2dd65082500226373344ed450124642994a4c4bc', 0, 'sostener', [], 'efecto de sostener', 'sustineo'), 'tenencia': ('noun', 1008368, 'fb3ddedd881f7c2f755680b885ff0c17530b07b51dae0f7439d37a1c27068476', 0, 'tener', [], 'posesión de algo', 'teneo')}
LATIN_IDS={"teneo":("n47770","tĕnĕo"),"detineo":("n13533","dē-tĭnĕo"),
           "retineo":("n41493","rĕ-tĭnĕo"),"sustineo":("n47146","sustĭnĕo")}
ALREADY=(*PRIOR_PACKETS,"stage643-prompt1-form-additional-memberships.json","stage643-prompt1-val-memberships.json","stage643-prompt1-viv-memberships.json")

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
            if el.get("key")!=k or el.findtext("orth")!=orth or (k!="teneo" and "teneo" not in (el.findtext(".//etym") or "")):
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
            w=loci[i]; pos,n,h,j,spanish_branch,extra,meaning,ancestor=CASES[w]
            r=json.loads(b); sense=r["senses"][j]
            q,=[q for q in candidates[w]["candidate_routes"] if q["pos"]==pos]
            if ((r["word"],r["lang_code"],r["pos"],i,sha256(b).hexdigest())!=(w,"es",pos,n,h)
                or not sense.get("glosses") or sense.get("form_of") or sense.get("alt_of")
                or (q["line"],q["raw_sha256"],q["pin"],q["key"])!=(n,h,NATIVE,["es",spanish_branch])
                or w.count("ten")!=1):
                raise ValueError("exact article or immutable proposal changed: "+w)
            editorial=dict.fromkeys((w,spanish_branch,*extra,"tener"))
            witnesses=[latin_nodes[a] for a in dict.fromkeys((ancestor,"teneo"))]
            rows.append(dict(language="es",family="ten",lemma=w,part_of_speech=pos,reading=meaning,native_edition_sha256=NATIVE,
                native_line=n,native_slot=j,native_sha256=h,spanish_proposal_head=spanish_branch,
                latin_witnesses=witnesses,editorial_witnesses=[RAE+a for a in editorial],unchanged_root="ten",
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
