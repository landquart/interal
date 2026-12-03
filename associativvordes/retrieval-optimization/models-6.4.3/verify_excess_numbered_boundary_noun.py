"""Rebind the exact relative-to-limit noun using its numbered classical source."""
from argparse import ArgumentParser
from hashlib import sha256
import json,re
from pathlib import Path
from lxml import etree
from inventory_stage643_exact_remaining_work import locked
from inventory_model_frequency_scopes import digest,dump
from reopen_classical_model_chains import E,H,LS_PIN,LS_URL,latin
from verify_manufactura_recipient_cohort import editorial

LABEL="excess-excedo-numbered-boundary-noun"
ID="et11:membership:2463"
ARCHIVE_GLOSS="The state of surpassing or going beyond a limit; the state of being beyond sufficiency, necessity, or duty; more than what is usual or proper."
def run(w,native,source,editors):
    if digest(source)!=LS_PIN:raise ValueError("unapproved Latin source")
    group,=[q for q in locked(w,"archival-model-scopes-4362.jsonl.gz","scope-intake-receipt.json","scope_sha256")
            if any(r["id"]==ID and r["input_partition"]=="development" for r in q["archive_scope_rows"])]
    a,=[q for q in locked(w,"integrated-model-scope-evidence.jsonl.gz","integrated-model-scope-evidence-receipt.json","scope_sha256") if q["scope"]==ID]
    n,=[q for q in locked(native,"classical-exact-model-route-evidence.jsonl.gz","classical-model-route-receipt.json","exact_route_sha256") if q["archive_id"]==ID]
    if (a["word"],a["language"],a["family"],a["gloss"],a["authority"],a["old_model"])!=(
        "excess","en","et11:family:ced",ARCHIVE_GLOSS,"exact_confirmed_archive_scope",group["model_id"]):
        raise ValueError("not exact admitted noun about going beyond a limit")
    if (n["word"],n["lexeme"],n["sense"],n["archived_pos"],n["native_locus"][2])!=("excess",a["lexeme"],a["sense"],"noun",0):
        raise ValueError("wrong lexical archive slot")
    old,=n["classical_chain"]
    if old["entry"]!="n16668" or old["documentary_etymon_text"]!="excedo, I. A. 2. and B. 2.":
        raise ValueError("historical noun did not name the intended numbered reference")
    lat={m[1].decode():m[0] for m in E.finditer(source.read_bytes()) if m[1] in (b"n16668",b"n16644")}
    par=lat["n16644"];pin=sha256(par).hexdigest()
    if sha256(lat["n16668"]).hexdigest()!=old["byte_sha256"] or pin!="4b15072f5ca7a0367dbed9f1187b988d0a77331b457fb4f8cef60b8d9c89ba5f" or latin(H.search(par)[1].decode())!="ex-cedo":
        raise ValueError("wrong named Latin verb or marked component")
    t=etree.fromstring(par)
    buf={};lit=fig=False
    for s in t.findall("sense"):
        level=int(s.get("level"))
        buf={k:v for k,v in buf.items() if k<level}
        buf[level]=s.get("n")
        if tuple(buf.values()) in {("I","A","2","a"),("I","B","2","a")} and "To go beyond" in "".join(s.itertext()):
            if tuple(buf.values())==("I","A","2","a"):lit=True
            else:fig=True
    if not (lit and fig):raise ValueError("numbered Latin senses do not show the boundary reading")
    pub=editorial("en-excess.html","181452e996de973c39212c6a719e47c0fbd6320d2c62ed9d3b02c50b40b131c9",
        "https://www.ahdictionary.com/word/search.html?q=excess",("The state of exceeding what is normal or sufficient","from Latin excessus"),editors)
    verb=editorial("en-exceed.html","d590412c7f8b38b2a7aaa8d1338bc0fe86201ecacbd7e51851541882eee2c987",
        "https://www.ahdictionary.com/word/search.html?q=exceed",("from Latin excēdere","ex-, ex- + cēdere"),editors)
    model="stage643:model:ced:en:prefix:out:ex"
    if a["documented_model"] not in (None,model):raise ValueError("existing scope would be overwritten")
    row=dict(archive_id=ID,language="en",family=a["family"],word="excess",lexeme=a["lexeme"],sense=a["sense"],
           first_component="ex-",stable_model=model,reference=[pub,verb,n["native_locus"],[LS_URL,"n16668",old["byte_sha256"]],
                        [LS_URL,"n16644",pin,["I.A.2.a","I.B.2.a"]]],
           decision_reason="The early noun has its own historical entry with both numbered verb roles referring to going beyond a boundary. The shared first formation is ex- plus cedere; a later nominal reading is not another earlier first model.",
           no_membership_or_frequency_transferred=True,production_changed=False)
    rc=dict(working_scope_count=1,new_memberships=0,frequencies_transferred=0,production_changed=False,output_sha256=dump(w/(LABEL+".jsonl.gz"),[row]))
    (w/(LABEL+"-receipt.json")).write_text(json.dumps(rc,sort_keys=True,indent=2)+"\n")
    print(rc)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","native","source","editors"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    run(a.work,a.native,a.source,a.editors)
