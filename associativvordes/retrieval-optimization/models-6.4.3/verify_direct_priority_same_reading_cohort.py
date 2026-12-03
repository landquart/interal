"""Rebind exact lexical meanings in the high-evidence development queue."""
from argparse import ArgumentParser
from hashlib import sha256
import json,tarfile
from pathlib import Path
from audit_english_gcide_historical_cues import ARCH,ENT,ETY,POS,URL,text
from inventory_stage643_exact_remaining_work import locked
from inventory_model_frequency_scopes import digest,dump
from reopen_classical_model_chains import E,H,LS_PIN,LS_URL,latin
from verify_manufactura_recipient_cohort import editorial

LABEL="direct-priority-same-reading-cohort"
# Evidence must match the archived reading exactly, even for another family
# that contains a lexical form also reviewed under a different anchor root.
CASES={
 "1106":("fac","en","edifice","noun","A building; a structure; an architectural fabric, especially a large and spectacular one.",
   "aedi-:lexical_compound","latin-pivot:aedifico",("n1139","n1140"),"aedesfacio",
   ("en-edifice.html","22f25e5e8de55d28663b11bfba144a9b8360746025dc3cd4182a05ad9459545e",
    "https://www.ahdictionary.com/word/search.html?q=edifice",("from Latin aedificium","from aedificāre","a building"))),
 "3657":("dic","en","dictation","noun","Dictating, the process of speaking for someone else to write down the words.",
   "-t-:frequentative","latin-pivot:dicto",("n13811","n13823"),"2. dico",
   ("en-dictation.html","054599d1b3098002d1d3ce08e3c04fcd9815deebe26e50c386a4187d88fd8895",
    "https://www.ahdictionary.com/word/search.html?q=dictation",("process of dictating material to another for transcription",))),
 "5751":("jur","fr","parjure","noun","forswearing, abjuration, false oath",
   "per-","prefix:false-oath:per",("n35132","n35134"),"per-jus",
   ("fr-parjure.html","a0122ac658fb9bc49dd80749170cd32970948f251d4c990c3c3ac524979864cc",
    "https://www.cnrtl.fr/etymologie/parjure",("Faux serment, violation de serment","Empr. au lat. perjurium"))),
 "12607":("viv","en","vivify","verb","To bring to life; to enliven.",
   "-fic-:lexical_compound","latin-pivot:vivificus",("n51233","n51234"),"vivus-facio",
   ("en-vivify.html","eb118e5929bc783a345f50e5b641d7da23dc4c21f59be31d3cf67da3100cb7df",
    "https://www.ahdictionary.com/word/search.html?q=vivify",("To give or bring life to","from Old French vivifier","from Late Latin vīvificāre"))),
 "12614":("viv","en","vivification","noun","The giving of life; vitalization; animation.",
   "-fic-:lexical_compound","latin-pivot:vivificus",("n51230","n51233","n51234"),"vivus-facio",None),
}

def gcide_noun(source):
    if digest(source)!=ARCH:raise ValueError("wrong independent dictionary edition")
    name,offset,pin="gcide-0.54/CIDE.V",834801,"1422658574ed8caa95e7d70ee5147cf86b25288db2d646a27d3e5d5e054e28aa"
    with tarfile.open(source,"r:xz") as tree: raw=tree.extractfile(name).read()
    first=ENT.match(raw,offset); nxt=ENT.search(raw,first.end()) if first else None
    data=raw[offset:nxt.start()] if nxt else b""
    if sha256(data).hexdigest()!=pin or text(first[1])!="Vivification" or text(POS.search(data)[1])!="n." or not text(ETY.search(data)[1]).startswith("[L. vivificatio") or "The act of vivifying" not in text(data):
        raise ValueError("expected exact original English noun")
    return [URL,name,offset,pin]

def run(w,native,lewis,editors,gcide):
    scopes={"et11:membership:"+i for i in CASES}
    dev={r["id"] for g in locked(w,"archival-model-scopes-4362.jsonl.gz","scope-intake-receipt.json","scope_sha256")
         for r in g["archive_scope_rows"] if r["id"] in scopes and r["input_partition"]=="development"}
    if dev!=scopes:raise ValueError("development scope identity changed")
    archive={r["scope"]:r for r in locked(w,"integrated-model-scope-evidence.jsonl.gz","integrated-model-scope-evidence-receipt.json","scope_sha256")
             if r["scope"] in dev or (r["word"],r["language"],r["family"])==("dictate","en","et11:family:dic")}
    working={r["archive_id"]:r for r in locked(native,"classical-exact-model-route-evidence.jsonl.gz","classical-model-route-receipt.json","exact_route_sha256")
             if r["archive_id"] in dev}
    if digest(lewis)!=LS_PIN:raise ValueError("wrong original Latin")
    latin_ids={z for c in CASES.values() for z in c[7]}
    lat={m[1].decode():m[0] for m in E.finditer(lewis.read_bytes()) if m[1].decode() in latin_ids}
    if len(lat)!=len(latin_ids):raise ValueError("unaccounted Latin article")
    dictate=[r for r in archive.values() if r["word"]=="dictate"]
    if len(dictate)!=1 or dictate[0]["documented_model"]!="stage643:model:dic:en:latin-pivot:dicto" or dictate[0]["documented_first_component"]!="-t-:frequentative":
        raise ValueError("documented exact English base changed")
    out=[]
    for i,(f,l,wrd,pos,gloss,component,tail,entries,anchor,publisher) in CASES.items():
        s="et11:membership:"+i
        r,a=archive[s],working[s]
        expected=(f"et11:family:{f}",l,wrd,gloss,"exact_confirmed_archive_scope")
        if (r["family"],r["language"],r["word"],r["gloss"],r["authority"])!=expected or r["role"]=="base" or r.get("owner"):
            raise ValueError("archive lexical identity changed")
        if (r["lexeme"],r["sense"],wrd,l,pos)!=(a["lexeme"],a["sense"],a["word"],a["language"],a["archived_pos"]) or a["native_locus"][2]!=0:
            raise ValueError("exact signed working article is not the expected reading")
        if tuple(z["entry"] for z in a["classical_chain"])!=entries or a["classical_chain"][-1]["documentary_etymon_text"]!=anchor:
            raise ValueError("historical edge not independently documented")
        src=[]
        for z in a["classical_chain"]:
            ident=z["entry"]; raw=lat[ident]
            if sha256(raw).hexdigest()!=z["byte_sha256"] or latin(H.search(raw)[1].decode())!=latin(z["word"]):
                raise ValueError("wrong original Latin lexical slot")
            src.append([LS_URL,ident,z["byte_sha256"]])
        pub=editorial(*publisher,editors) if publisher else gcide_noun(gcide)
        model=f"stage643:model:{f}:{l}:{tail}"
        if r["documented_model"] not in (None,model):raise ValueError("different established formation")
        reason=(
            "The exact general building noun reaches aedificium via aedifico; aedes is the lexical compound component relative to fac."
            if f=="fac" else "The transcription reading goes from dictatio to the same early frequentative model as dictate, not a separate first -ion branch."
            if f=="dic" else "The false-oath interpretation reaches perjurium and perjurus; the noun meaning person who gives false testimony is not used."
            if f=="jur" else "This is the vivus family scope: facio is the complementary lexical compound component, not vivi- from the distinct fac root viewpoint.")
        out.append(dict(archive_id=s,family=r["family"],language=l,word=wrd,lexeme=r["lexeme"],sense=r["sense"],
            first_component=component,stable_model=model,reference=[pub,a["native_locus"],*src],decision_reason=reason,
            no_membership_or_frequency_transferred=True,production_changed=False))
    rc=dict(working_scope_count=len(out),new_memberships=0,frequencies_transferred=0,
        production_changed=False,output_sha256=dump(w/(LABEL+".jsonl.gz"),out))
    (w/(LABEL+"-receipt.json")).write_text(json.dumps(rc,sort_keys=True,indent=2)+"\n")
    print(rc)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","native","lewis","editors","gcide"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    run(a.work,a.native,a.lewis,a.editors,a.gcide)
