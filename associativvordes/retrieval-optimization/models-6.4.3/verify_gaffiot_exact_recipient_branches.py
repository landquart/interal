"""Bind exact independently documented recipient branches to Gaffiot and Lewis & Short."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
from lxml import etree as X
import json
from audit_gaffiot_1934_exact_absent_donors import PIN,SRC
from audit_remaining_earliest_source_paths import locked
from inventory_model_frequency_scopes import digest,dump
from reopen_classical_model_chains import E,H,LS_PIN,LS_URL,latin

# Formation decisions after editorial review of the exact recipient reading.
# Each source row is verified literally; no spelling-only family inference.
CASES={
 "3870":("dormitory","en","dorm","noun","dormitorium",53395,"dormitorius","n14754","dormitorium","-torius","latin-pivot:dormitorius","https://www.merriam-webster.com/dictionary/dormitory"),
 "3874":("Dormitorium","de","dorm","noun","dormitorium",53395,"dormitorius","n14754","dormitorium","-torius","latin-pivot:dormitorius","https://www.duden.de/rechtschreibung/Dormitorium"),
 "3883":("dormitorio","es","dorm","noun","dormitorium",53395,"dormitorius","n14754","dormitorium","-torius","latin-pivot:dormitorius","https://dle.rae.es/dormitorio"),
 "4288":("deflection","en","flex","noun","deflexio",46086,"deflecto","n12704","flecto","de-","prefix:away:de","https://www.merriam-webster.com/dictionary/deflect"),
 "10636":("designate","en","sign","verb","designatus",48474,"designo","n13382","signo","de-","prefix:away:de","https://www.merriam-webster.com/dictionary/designate"),
 "12479":("diversion","en","vert","noun","diuersio",52530,"diuerto","n14551","verto","dis-","prefix:away:dis","https://www.merriam-webster.com/dictionary/diversion"),
 "12544":("diversione","it","vert","noun","diuersio",52530,"diuerto","n14551","verto","dis-","prefix:away:dis","https://www.treccani.it/vocabolario/diversione/"),
}
WHY={
 "dormitorium":"The separately printed exact Latin noun is explicitly the substantivized adjective dormitorius, which Lewis and Short documents in the same article. The three exact modern dictionary senses refer to sleeping rooms; the substantive neuter is not a second first derivative.",
 "deflexio":"Gaffiot explicitly derives the attested noun from de-flecto, agreeing with the original editor's segmentation for the exact deflecting verb. The case is scoped only to the frozen action/result noun reading.",
 "designatus":"The exact contextual verb proceeds through the Latin participle, which the two independent dictionaries link to de-signo with the meaning of marking out. The participle is not an independent earliest suffix model.",
 "diuersio":"Gaffiot's separately printed noun names diverto, and Lewis and Short documents the turning-away branch. The independently confirmed exact modern receiving reading falls under that lexical route; no historical sense frequency is copied.",
}
def run(w,source,lewis):
    if (digest(source),digest(lewis))!=(PIN,LS_PIN):raise ValueError("historical source edition changed")
    tree=X.parse(str(source),X.XMLParser(no_network=True,resolve_entities=False))
    lines={a.sourceline:a for a in tree.findall("./text/body/div0/entryFree")}
    earlier={m[1].decode():m[0] for m in E.finditer(lewis.read_bytes())}
    h=locked(w,"classical-exact-model-route-evidence.jsonl.gz","classical-model-route-receipt.json","exact_route_sha256")
    s=locked(w,"integrated-model-scope-evidence.jsonl.gz","integrated-model-scope-evidence-receipt.json","scope_sha256")
    out=[]
    for n,(word,l,f,p,don,line,parent,aid,anc,component,model,publisher) in CASES.items():
        i="et11:membership:"+n; x,y=h[i],s[i]
        m=f"stage643:model:{f}:{l}:{model}"
        if (y["word"],y["family"],y["language"],x["archived_pos"],x["lexeme"],x["sense"])!=(word,"et11:family:"+f,l,p,y["lexeme"],y["sense"]) or y["role"]=="base" or y["documented_model"] not in (None,m) or y["authority"] not in {"exact_confirmed_archive_scope","prior_owner_working_scope"} or y.get("owner_derivative_rank_exclusion"):
            raise ValueError(("not the exact previously confirmed lexical scope",i))
        if x["latin_mention_sequence"][0]["key"]!=don:raise ValueError(("the original current source names a different donor",i))
        a=lines[line]; b=earlier[aid]
        if latin(a.findtext("orth")).replace("-","")!=don or not any(parent in latin(t).replace("-","") for t in a.xpath("./latin/text()")) or latin(H.search(b)[1].decode()).replace("-","")!=parent or latin(anc) not in latin(b.decode()).replace("-",""):
            raise ValueError(("historical evidence changed",i))
        if don=="dormitorium" and b">subst.</hi>" not in b: raise ValueError("Latin edition lacks the noun classification")
        if don=="designatus" and "part. p." not in "".join(a.itertext()):raise ValueError("Latin source lost the inflection classification")
        out.append(dict(archive_id=i,word=word,language=l,family=y["family"],lexeme=y["lexeme"],sense=y["sense"],
            exact_archive_POS=p,stable_model=m,first_component=component,decision_reason=WHY[don],
            reference=[[SRC,"Digital Gaffiot 1934 A–F, 2015-02-16",don,line,sha256(X.tostring(a,encoding="UTF-8",with_tail=False)).hexdigest()],
              [LS_URL,aid,sha256(b).hexdigest()],publisher,["pinned_current_lexical_scope",x["native_locus"]]],
            membership_unchanged=True,frequency_transferred=False,production_changed=False))
    name="gaffiot1934-exact-recipient-branches"
    receipt=dict(exact_scopes=len(out),distinct_published_exact_donors=len({v[4] for v in CASES.values()}),
        language_counts=dict(Counter(v["language"] for v in out)),gaffiot_xml_pin=PIN,Lewis_Short_pin=LS_PIN,
        production_changed=False,output_sha256=dump(w/(name+".jsonl.gz"),out))
    (w/(name+"-receipt.json")).write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n")
    print(json.dumps(receipt,indent=2))
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","source","lewis"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.source,a.lewis)
