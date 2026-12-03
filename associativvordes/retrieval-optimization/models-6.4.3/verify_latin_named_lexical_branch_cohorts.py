"""Extend exact current readings from source-attested, separately checked Latin nodes."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
from hashlib import sha256
import gzip,json,re
from inventory_model_frequency_scopes import dump,digest
from reopen_classical_model_chains import LS_PIN,LS_URL,E,H
from verify_english_gcide_first_models import load

# A key requires the explicit documentary role, not the visible suffix of
# the modern word. Pivots with incompatible alternatives are not mapped.
RULE={
 "pugn":("repugnans","prefix:against:re","re-","n41260","n41266","v. repugno","to fight against"),
 "volu_comp":("convolutus","prefix:together:con","con-","n11048","n11049","from convolvo","to roll together"),
 "volu":("volumen","latin-pivot:uolumen","-men","n51331","n51331","volvo; a thing that is rolled","volvo; a thing that is rolled"),
 "voc":("vocatio","latin-pivot:uocatio","-tio","n51251","n51266","voco, a calling","vŏco"),
 "ten":("abstinens","prefix:away:abs","abs-","n239","n242","v. abstineo","teneo"),
 "clam":("clamor","latin-pivot:clamor","-or","n8479","n8478","clamo","clāmo"),
}
ALLOW={
 "9561":("pugn","repugnant","arousing disgust","borrowed from latin repugnans"),
 "9571":("pugn","répugnant","disgusting","borrowed from latin repugnantem"),
 "9581":("pugn","repugnante","repulsive","borrowed from latin repugnantem"),
 "9585":("pugn","ripugnante","repulsive","borrowing from latin repugnantem"),
 "12813":("volu","volume","a roll or scroll","from latin volūmen"),
 "12825":("volu","Volumen","volume","borrowing from latin volūmen"),
 "12835":("volu","volume","a written work","borrowing from latin volūmen"),
 "12855":("volu","volume","volume","from latin volūmen"),
 "12814":("volu_comp","convolution","360°","borrowed from latin convolutus"),
 "12836":("volu_comp","convolution","convolution","formed from latin convolutus"),
 "12856":("volu_comp","convoluzione","convolution","formed from latin convolutus"),
 "12668":("voc","vocation","a divine calling","from latin vocātiō"),
 "12734":("voc","vocazione","vocation","borrowing from latin vocātiōnem"),
 "11765":("ten","abstinent","refraining from indulgence","from latin abstinēns"),
 "11790":("ten","abstinent","teetotal","borrowed from latin abstinentem"),
 "11828":("ten","astinente","abstemious","borrowing from latin abstinentem"),
 "2726":("clam","clamour","standard spelling of clamor","from latin clāmor"),
}
# Do not carry a noun's model as a verb through an explicitly ambiguous
# verb gloss, or convert 'ease' into a source for an equipment reading.
HOLD={"2725":"Existing verb archive cannot adopt noun clamor; visible source flags an independent verb reading.",
      "1112":"Exact equipment sense not established by an earlier meaning of ease by itself.",
      "3403":"Back-formation defensible; choose exact don- versus da-root first historical model under existing owner boundary before assigning."}
def run(work,lewis):
    if digest(lewis)!=LS_PIN:raise ValueError("incorrect independently pinned edition")
    m=set(z[3] for z in RULE.values())|set(z[4] for z in RULE.values())
    ls={}
    for e in E.finditer(lewis.read_bytes()):
        k=e[1].decode()
        if k in m:ls[k]=(sha256(e[0]).hexdigest(),re.sub(r"<[^>]+>","",e[0].decode()))
    b=gzip.decompress((work/"classical-exact-model-route-evidence.jsonl.gz").read_bytes())
    if sha256(b).hexdigest()!=json.loads((work/"classical-model-route-receipt.json").read_text())["exact_route_sha256"]:
        raise ValueError("current scoped source has changed")
    r={q["archive_id"]:q for q in map(json.loads,b.splitlines())}
    s={q["scope"]:q for q in load(work,"integrated-model-scope-evidence","scope_sha256")}
    out=[]
    for id,(type_,word,gl,quote) in ALLOW.items():
        k=f"et11:membership:{id}";a=r[k];q=s[k];h,sub,first,child,parent,v,z=RULE[type_]
        f=type_.split("_",1)[0];l=a["language"];m=f"stage643:model:{f}:{l}:{sub}"
        if q["authority"]!="exact_confirmed_archive_scope" or q["role"]=="base" or q["word"]!=word or q["documented_model"] not in (None,m) or q["family"]!=f"et11:family:{f}" or gl not in q["gloss"].casefold():
            raise ValueError(("exact archive reading drift",id,q["gloss"]))
        if (a["word"],a["lexeme"],a["sense"])!=(word,q["lexeme"],q["sense"]) or a["unlinked_latin_mentions"] or a["status"] not in {"independent_single_historical_head","independent_directed_classical_chain_on_exact_native_scope"} or len(a["classical_chain"])==0 or a["classical_chain"][0]["entry"]!=child or quote not in a["native_etymology"].casefold():
            raise ValueError(("pinned native lexical ancestry drift",id))
        if v not in ls[child][1] or z not in ls[parent][1]:raise ValueError(("pinned ancient orientation drift",id,child,parent))
        out.append(dict(archive_id=k,word=word,language=l,family=q["family"],lexeme=q["lexeme"],sense=q["sense"],
            exact_archive_POS=a["archived_pos"],first_component=first,stable_model=m,
            reference=[["scoped_current_native_article",a["native_locus"]],[LS_URL,child,ls[child][0]],[LS_URL,parent,ls[parent][0]]],
            decision_reason="The attested immediate donor and independently documented ancient parent preserve the first formation; no loan transfer or arbitrary modern suffix selection.",
            membership_changed=False,no_frequency_imputed=True,production_changed=False))
    name="latin-numbered-and-independent-lexical-branch-cohorts"
    t=dict(accepted_documented_archival_histories=len(out),per_language=dict(Counter(x["language"] for x in out)),
      route_naming_counts=dict(Counter(v[0] for v in ALLOW.values())),editorial_holds=HOLD,production_changed=False,
      output_sha256=dump(work/(name+".jsonl.gz"),out))
    (work/(name+"-receipt.json")).write_text(json.dumps(t,indent=2,sort_keys=True)+"\n")
    print(t)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__);p.add_argument("--work",type=Path,required=True);p.add_argument("--lewis",type=Path,required=True);a=p.parse_args();run(a.work,a.lewis)
