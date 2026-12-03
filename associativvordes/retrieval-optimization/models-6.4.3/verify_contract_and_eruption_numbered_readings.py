"""Attest the independently checked business-agent noun and outward eruption noun."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json
from lxml import etree
from inventory_stage643_exact_remaining_work import locked
from inventory_model_frequency_scopes import digest,dump
from reopen_classical_model_chains import E,H,LS_PIN,LS_URL,latin
from verify_manufactura_recipient_cohort import editorial

LABEL="contract-and-eruption-numbered-readings"
SET={
 "12155":dict(family="trah",language="en",word="contractor",gloss="A person or company that builds or improves buildings or structures.",
    a="n10864",p="n10877",pin="2d3a5efa9ba3d8bb8bc4bc017ae91a1f4fc5d0ec9b8c207be9b797fcaa565e02",
    note="contraho, I. B. 2.",role=("I","B","2"),cue="to make a contract, conclude a bargain",
    stem="con-traho",comp="con-",tail="prefix:together:con",
    publisher=("en-contractor.html","92068c6a87b435285b500792198dce81962c6eaee9ff1909b7507ed45fd42c7f",
        "https://www.ahdictionary.com/word/search.html?q=contractor",("perform services at a specified price","especially for construction work")),
    extra=("en-contract.html","730e6fdefb4aa5a44c0c98f56c611cf7a710b00d8abe89ceee04cc3d9e8d1481",
        "https://www.ahdictionary.com/word/search.html?q=contract",("contrahere, to draw together, make a contract","trahere, to draw")),
    reason="The construction-service agent is documented separately from the contracting-muscle noun. The exact Latin named source, contraho I.B.2, is the business-contract branch; its earlier con-traho formation is shared before the later agent nominalization."),
 "10108":dict(family="rup",language="it",word="eruzione",gloss="eruption",
    a="n16208",p="n16205",pin="5978816f561c8c50760865615fc9998c095eb15f28bfb9ace6447eeef6f58b5d",
    note="erumpo, II.",role=("II",),cue="to break out, to burst",
    stem="e-rumpo",comp="e- (< ex-)",tail="prefix:out:ex",
    publisher=("it-eruzione.html","4fd8a72b0ce47ff398636667cfd2063b3f10c0bea69067893d2191be344c7007",
        "https://www.treccani.it/vocabolario/eruzione/",("eruptio -onis","erumpĕre","fuoriuscita improvvisa")),
    extra=None,
    reason="The eruption noun is the outcome of an outward bursting; the historical entry explicitly points to erumpo II, the intransitive break-out reading. The forward lexical branch e- + rumpo comes before the noun suffix."),
}

def run(w,native,source,ed):
    if digest(source)!=LS_PIN:raise ValueError("unapproved Latin source")
    ids={"et11:membership:"+i for i in SET}
    dev={r["id"] for q in locked(w,"archival-model-scopes-4362.jsonl.gz","scope-intake-receipt.json","scope_sha256")
         for r in q["archive_scope_rows"] if r["id"] in ids and r["input_partition"]=="development"}
    if ids!=dev:raise ValueError("not a development scope")
    archive={q["scope"]:q for q in locked(w,"integrated-model-scope-evidence.jsonl.gz","integrated-model-scope-evidence-receipt.json","scope_sha256") if q["scope"] in dev}
    native_rows={q["archive_id"]:q for q in locked(native,"classical-exact-model-route-evidence.jsonl.gz","classical-model-route-receipt.json","exact_route_sha256") if q["archive_id"] in dev}
    loci={x[k] for x in SET.values() for k in ("a","p")}
    lat={m[1].decode():m[0] for m in E.finditer(source.read_bytes()) if m[1].decode() in loci}
    out=[]
    for i,x in SET.items():
        key="et11:membership:"+i; a,r=native_rows[key],archive[key]
        f,l,v=x["family"],x["language"],x["word"]
        authority="prior_owner_working_scope" if i=="10108" else "exact_confirmed_archive_scope"
        if (r["family"],r["language"],r["word"],r["gloss"],r["authority"])!=(f"et11:family:{f}",l,v,x["gloss"],authority) or r["role"]=="base" or r.get("owner"):
            raise ValueError(("different already admitted reading",i,r["family"],r["authority"]))
        if (a["word"],a["lexeme"],a["sense"],a["archived_pos"],a["native_locus"][2])!=(v,r["lexeme"],r["sense"],"noun",0):
            raise ValueError("wrong original lexical scope")
        old,=a["classical_chain"]
        par=lat[x["p"]]; pin=sha256(par).hexdigest()
        if (old["entry"],old["byte_sha256"],old["documentary_etymon_text"],pin,latin(H.search(par)[1].decode()))!=(
           x["a"],sha256(lat[x["a"]]).hexdigest(),x["note"],x["pin"],x["stem"]):
            raise ValueError("wrong original numbered source or formative role")
        tree=etree.fromstring(par)
        buf={};found=False
        for s in tree.findall("sense"):
            level=int(s.get("level"))
            buf={k:v for k,v in buf.items() if k<level};buf[level]=s.get("n")
            if tuple(buf.values())==x["role"] and x["cue"] in "".join(s.itertext()):
                found=True
        if not found:raise ValueError("named role not found on that numbered path")
        mod=f"stage643:model:{f}:{l}:{x['tail']}"
        if r["documented_model"] not in (None,mod):raise ValueError("existing scope would be overwritten")
        refs=[editorial(*x["publisher"],ed),a["native_locus"],[LS_URL,x["a"],old["byte_sha256"]],[LS_URL,x["p"],pin,list(x["role"])]]
        if x["extra"]:refs.append(editorial(*x["extra"],ed))
        out.append(dict(archive_id=key,language=l,family=r["family"],word=v,lexeme=r["lexeme"],sense=r["sense"],
           first_component=x["comp"],stable_model=mod,reference=refs,decision_reason=x["reason"],
           no_membership_or_frequency_transferred=True,production_changed=False))
    rc=dict(working_scope_count=len(out),new_memberships=0,frequencies_transferred=0,
        production_changed=False,output_sha256=dump(w/(LABEL+".jsonl.gz"),out))
    (w/(LABEL+"-receipt.json")).write_text(json.dumps(rc,sort_keys=True,indent=2)+"\n")
    print(rc)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","native","source","editors"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    run(a.work,a.native,a.source,a.editors)
