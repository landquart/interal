"""Rebind five fresh Spanish viv- documentary member candidates, not an index edit."""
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
FAMILY="et11:element:viv"
CASES={'viviente': ('adj', 28311, 'a375c3c3253a534a49a39329b94ab4422933f2fc57db9b820f7eff2b0f3185d0', 0, 'vivir', [], 'que está vivo', 'vivo'), 'vivamente': ('adv', 113483, '234f423ef0fa36a25207b633a1d2d3be6f515c855a496e2c7fff1f351fecaea6', 0, 'vivo', [], 'de manera intensa o viva', 'vivus'), 'vivencia': ('noun', 28315, '89de997a2a18d91a1d7be4228e7901a36c22620c1b90834d6b22f140f8304e10', 0, 'vivir', [], 'experiencia incorporada a la vida de alguien', 'vivo'), 'sobreviviente': ('adj', 101435, 'b9ec245dc9199a78feaeeba7b05a86791b9a219b96c75889cfa9be3d0144defb', 0, 'sobrevivir', [], 'que sobrevive', 'supervivo'), 'vivificante': ('adj', 949301, '7b4e9789163b20be48520edb9f5cafaba7fbc60ec60cb620d4eda45c85e0fc86', 0, 'vivificar', [], 'que da fuerzas o vida', 'vivifico')}
LATIN_IDS={"vivo":("n51238","vīvo"),"vivus":("n51239","vīvus"),
           "supervivo":("n46921","super-vīvo"),"vivifico":("n51233","vīvĭfĭco")}
ALREADY=(*PRIOR_PACKETS,"stage643-prompt1-form-additional-memberships.json","stage643-prompt1-val-memberships.json")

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
            if el.get("key")!=k or el.findtext("orth")!=orth or (k=="vivus" and el.findtext(".//etym")!="vivo"):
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
                or not (w.startswith("viv") or w.startswith("sobreviv"))):
                raise ValueError("exact article or immutable proposal changed: "+w)
            editorial=dict.fromkeys((w,spanish_branch,*extra,"vivir"))
            witnesses=[latin_nodes[a] for a in dict.fromkeys((ancestor,"vivo"))]
            rows.append(dict(language="es",family="viv",lemma=w,part_of_speech=pos,reading=meaning,native_edition_sha256=NATIVE,
                native_line=n,native_slot=j,native_sha256=h,spanish_proposal_head=spanish_branch,
                latin_witnesses=witnesses,editorial_witnesses=[RAE+a for a in editorial],unchanged_root="viv",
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
