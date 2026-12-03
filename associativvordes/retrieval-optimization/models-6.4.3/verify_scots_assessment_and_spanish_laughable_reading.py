"""Attest a historical assessment noun and the laugh-provoking adjective."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from inventory_stage643_exact_remaining_work import locked
from inventory_model_frequency_scopes import digest,dump
from reopen_classical_model_chains import E,H,LS_PIN,LS_URL,latin
from verify_manufactura_recipient_cohort import editorial

LABEL="scots-assessment-and-spanish-laughable-readings"
CASES={
 "1190":("fac","en","modification","noun","The act of assessing and prescribing a payment, penalty, price, valuation, etc.",0,
   ("n29377","n29381"),"modi-:lexical_compound","latin-pivot:modifico",
   "The historical assessment noun is separately documented in Scots. Whether the noun continued the French/Latin noun directly or was renewed from the local verb, the shared first formative branch is Latin modificor, from modus and facio. The generic change reading was not substituted."),
 "10044":("rid","es","risible","adj","risible, laughable",0,
   ("n41783","n41740"),"-bilis:deverbal_adjective","latin-pivot:risibilis",
   "The Spanish archive adjective is the cause-of-laughter or laughable sense (DLE 24 sense 2), not the separate sense of being capable of laughing. The earliest lexical formative branch is Latin risibilis from rideo."),
}

def publisher_evidence(folder,i):
    if i=="1190":
        return [
            editorial("en-scots-modify.html","826a1114560f866356dcc8fed646d8ad8d0c9eaf227ac71dd61e873d43085dc3",
                "https://www.dsl.ac.uk/entry/snd/modify",("to assess at a certain or precise amount","modification, the process of assessing a minister's stipend"),folder),
            editorial("en-modify.html","7843ec6f31d472cb18dfb3b1a63b562dc91e62facad2928b9b22090bdcdaebfb",
                "https://www.ahdictionary.com/word/search.html?q=modify",("Latin modificāre, to measure, limit","modus, measure","-ficāre"),folder)]
    excerpt=folder/"es-risible-excerpt.json"
    h=digest(excerpt)
    if h!="c85d81b700bdf03f1a7cb122e5d2a2198240688c18b26ff1d64428955e4e3169":raise ValueError("DLE editorial excerpt changed")
    x=json.loads(excerpt.read_text())
    if (x["source"],x["capture_kind"],x["article"])!=("https://dle.rae.es/risible","limited_editorial_excerpt_via_search_not_full_page","# risible") or (
      "risibĭlis" not in x["etymology"] or "Capaz de reírse" not in x["contrast"] or "2. 2. adj." not in x["target"] or "Que causa risa" not in x["target"]):
        raise ValueError("wrong DLE adjective or meaning")
    return [[x["source"],"DLE 24 sense 2",x["capture_kind"],h]]

def run(w,native,lewis,editors):
    ids={"et11:membership:"+i for i in CASES}
    dev={r["id"] for q in locked(w,"archival-model-scopes-4362.jsonl.gz","scope-intake-receipt.json","scope_sha256")
         for r in q["archive_scope_rows"] if r["id"] in ids and r["input_partition"]=="development"}
    if ids!=dev:raise ValueError("development scope identity changed")
    archive={q["scope"]:q for q in locked(w,"integrated-model-scope-evidence.jsonl.gz","integrated-model-scope-evidence-receipt.json","scope_sha256") if q["scope"] in dev}
    native_rows={q["archive_id"]:q for q in locked(native,"classical-exact-model-route-evidence.jsonl.gz","classical-model-route-receipt.json","exact_route_sha256") if q["archive_id"] in dev}
    if digest(lewis)!=LS_PIN:raise ValueError("wrong Latin edition")
    loci={x for r in CASES.values() for x in r[6]}
    lat={m[1].decode():m[0] for m in E.finditer(lewis.read_bytes()) if m[1].decode() in loci}
    if set(lat)!=loci or b"<etym>rideo</etym>" not in lat["n41783"] or b"<etym>modificor</etym>" not in lat["n29377"]:
        raise ValueError("historical ancestor links do not agree")
    out=[]
    for i,(family,language,word,pos,gloss,slot,nodes,component,tail,reason) in CASES.items():
        key="et11:membership:"+i; a,r=native_rows[key],archive[key]
        if (r["family"],r["language"],r["word"],r["gloss"],r["authority"])!=(f"et11:family:{family}",language,word,gloss,"exact_confirmed_archive_scope") or r["role"]=="base" or r.get("owner"):
            raise ValueError(("different already admitted reading",i))
        if (a["word"],a["lexeme"],a["sense"],a["archived_pos"],a["native_locus"][2])!=(word,r["lexeme"],r["sense"],pos,slot):
            raise ValueError("original lexical scope not found")
        if tuple(z["entry"] for z in a["classical_chain"])!=nodes or any(sha256(lat[z["entry"]]).hexdigest()!=z["byte_sha256"] or
             latin(H.search(lat[z["entry"]])[1].decode())!=latin(z["word"]) for z in a["classical_chain"]):
            raise ValueError("the independently attested classical chain changed")
        mod=f"stage643:model:{family}:{language}:{tail}"
        if r["documented_model"] not in (None,mod):raise ValueError("different prior first model")
        refs=[*publisher_evidence(editors,i),a["native_locus"],*[[LS_URL,z["entry"],z["byte_sha256"]] for z in a["classical_chain"]]]
        out.append(dict(archive_id=key,language=language,family=r["family"],word=word,lexeme=r["lexeme"],sense=r["sense"],
           first_component=component,stable_model=mod,reference=refs,decision_reason=reason,
           no_membership_or_frequency_transferred=True,production_changed=False))
    rc=dict(working_scope_count=len(out),new_memberships=0,frequencies_transferred=0,
        production_changed=False,output_sha256=dump(w/(LABEL+".jsonl.gz"),out))
    (w/(LABEL+"-receipt.json")).write_text(json.dumps(rc,sort_keys=True,indent=2)+"\n")
    print(rc)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","native","lewis","editors"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    run(a.work,a.native,a.lewis,a.editors)
