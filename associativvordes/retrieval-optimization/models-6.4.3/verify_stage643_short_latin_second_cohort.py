"""Reproduce the second development cohort supported by publisher and Latin evidence."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import gzip,json,sqlite3
from reopen_classical_model_chains import E,H,LS_URL
from inventory_model_frequency_scopes import digest
from verify_stage643_short_latin_bindings import ROUTE_PIN,DB_PIN,LS_PIN,read_gz
from load_stage643_reviewed_model_batches import EXCLUSIONS

HEAD="03f0e96348f0c821523f54a4996d47853d8d8087"
BLOCKERS="c86398840ef9fc7c3b3d9da94dcc46c4e581fe36c8481b604210925438fb2a8f"
NATIVE={"en":"4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99",
        "es":"b25cd18584e510c516e4c9afac42a87e5acfd6bc1a13ea96a94057899521a427"}
CASES={
 "5716":("en","jur","perjury","noun",43060,0,"The deliberate giving of false or misleading testimony under oath.","58cdda8bc9eb9bd3d67be0920b73717260ddda309e761dd45809fcc98f91eb9d",
   "n35133",("n35132","n35134"),"prefix:false-oath:per","per-","https://www.oxfordlearnersdictionaries.com/definition/english/perjury",
   "The documented false-oath interpretation of per- precedes the nominal formation; this is not the unrelated completion use of per-."),
 "5769":("es","jur","perjurio","noun",132950,0,"perjury","1a924685223f0b25458cfb38eb396fc9da3d08fe70066093a31db04ff451920f",
   "n35132",("n35134",),"prefix:false-oath:per","per-","https://dle.rae.es/perjurio",
   "The RAE's noun comes from Latin periurium; Lewis and Short links it to perjurus with the independently attested false-oath relation."),
 "3937":("en","err","erratum","noun",55418,1,"An error, especially one in a printed work.","4c92eff00614f7d41eaf20dda405548513dec4caf04b51da7fd5379e74c5cdb2",
   "n16179",("n16181",),"latin-pivot:erratum","participial_neuter_nominalization","https://www.ahdictionary.com/word/search.html?q=erratum",
   "The error noun is a substantivized Latin neuter participle of errare. No reading about a published notice is brought into the archive."),
 "5307":("es","hered","hereditario","adj",221155,0,"hereditary","3d4e62d5a3a3974434fecca593c4dcf80468e8b1c15f45a80b747ac21637a808",
   "n20522",("n20523","n20528"),"latin-pivot:hereditas","-itas:denominal_inheritance_noun","https://dle.rae.es/hereditario",
   "The RAE Latin antecedent hereditarius comes from hereditas and heres; the later adjective suffix does not replace the first inheritance noun."),
 "4448":("es","form","conforme","adj",40980,0,"in agreement","616be9cc3038d1fb6391e13888449c834e100f3f6d82f19aa3a22c6fe4394601",
   "n10190",(),"prefix:agreement:con","con-","https://dle.rae.es/conforme",
   "The RAE adjective continues conformis on forma, preserving the documented agreement prefix. No conjunction, noun or interjection is included."),
 "11227":("en","strig","stricture","noun",107739,0,"A rule restricting behaviour or action.","1e71bd8bb2086320fec61cfa904f458f5d0d32a9efcc4b77533f20e6009e7af1",
   "n45576",("n45575","n45590"),"latin-pivot:strictura","-ura:deverbal_action_noun","https://www.merriam-webster.com/dictionary/stricture",
   "The archived restrictive-rule use is attested separately from medical narrowing and censure. The Late Latin action noun strictura is formed from the participial stem, not a prefixed restringere branch."),
}
LATIN={
 "n35132":("perjūrĭum",b"<etym>perjurus</etym>"),"n35134":("perjūrus",b"<etym>per-jus</etym>"),
 "n20522":("hērēdĭtārĭus",b"<etym>hereditas</etym>"),"n20523":("hērēdĭtas",b"<etym>heres</etym>"),
 "n10190":("conformis",b"<etym>forma</etym>"),"n45590":("stringo",b"root strig"),
}

def run(base,blockers,routes,source,en,es,out):
    if digest(base)!=DB_PIN or digest(source)!=LS_PIN:raise ValueError("locked archive or Latin changed")
    w=Path(__file__).parent
    blocked=set()
    for file in EXCLUSIONS:
        with gzip.open(w/file,"rt",encoding="utf-8") as s:
            blocked.update((q["language"],q["word"].casefold()) for q in map(json.loads,s))
    targets={f"et11:membership:{k}" for k in CASES}
    pools={i:r["old_model"] for r in read_gz(blockers,BLOCKERS) for i in r["scopes_awaiting_current_formative_proof"] if i in targets}
    routes={i:r for r in read_gz(routes,ROUTE_PIN) for i in r["scopes"] if i in targets}
    by_l={}
    for l,path in (("en",en),("es",es)):
        if digest(path)!=NATIVE[l]:raise ValueError("native dictionary changed")
        lines={q[4] for q in CASES.values() if q[0]==l}
        with gzip.open(path,"rb") as s:
            found={}
            for i,b in enumerate(s,1):
                if i in lines:found[i]=b
                if len(found)==len(lines):break
        by_l[l]=found
    want={node for q in CASES.values() for node in (q[8],*q[9])}
    latin={m[1].decode():m[0] for m in E.finditer(source.read_bytes()) if m[1].decode() in want}
    for node,(head,etym) in LATIN.items():
        b=latin[node]
        if H.search(b)[1].decode()!=head or etym not in b:raise ValueError("documentary anchor drift")
    output=[]
    with sqlite3.connect(base.resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as db:
        for id,q in sorted(CASES.items()):
            la,fa,word,pos,line,slot,gloss,d,head,older,suffix,component,url,why=q
            i=f"et11:membership:{id}";f=f"et11:family:{fa}";g=routes[i]
            if ((g["lookup_status"],g["language"],g["family"],g["archival_model"])!=("unique_documentary_head",la,f,pools[i])
                or (la,word.casefold()) in blocked):raise ValueError("not unique non-excluded development route")
            entry,=g["heads"]
            if (entry["entry"],entry["entry_sha256"])!=(head,sha256(latin[head]).hexdigest()):
                raise ValueError("route head changed")
            row=by_l[la][line]; n=json.loads(row);s=n["senses"][slot]
            if (sha256(row).hexdigest()!=d or (n["word"],n["lang_code"],n["pos"])!=(word,la,pos) or gloss not in s["glosses"]
                or s.get("form_of") or s.get("alt_of")):raise ValueError("exact recipient drift")
            a=db.execute("select family,language,word,lexeme_id,sense_id,role,model_id,status,payload from archival_diagnostic where id=? and split='development'",(i,)).fetchone()
            if not a or a[:3]!=(f,la,word) or a[5]=="base" or a[6:8]!=(pools[i],"derivative_working_only"):
                raise ValueError("archive status drift")
            af=json.loads(a[8])
            if af["source_status"]!="confirmed" or af["gloss"]!=gloss:raise ValueError("archive sense drift")
            output.append(dict(scope=i,family=f,language=la,word=word,lexeme=a[3],sense=a[4],role=a[5],old_model=a[6],base_status=a[7],gloss=gloss,
                documented_model=f"stage643:model:{fa}:{la}:{suffix}",documented_first_component=component,
                development_only=True,authority="exact_confirmed_archive_scope",frequency_F=None,
                source=dict(publisher=url,Latin_edition=LS_URL,Latin_sha256=LS_PIN,entry=entry,
                earlier=[dict(node=n,head=H.search(latin[n])[1].decode(),hash=sha256(latin[n]).hexdigest()) for n in older],
                native_edition_sha256=NATIVE[la],line=line,slot=slot,raw_sha256=d),decision_reason=why))
    receipt=dict(head=HEAD,archival_blocker_input_sha256=BLOCKERS,route_batch_sha256=ROUTE_PIN,bindings=len(output),records=output,
        production_changed=False,global_representative_certified=False,membership_changed=False,frequency_changed=False,applied_to_experimental_registry=False,
        withheld={"478":"AHD derives Medieval Latin scriptorium from scriptus; alternate native route uses scriptor. Hold the first derivative slot.",
                  "145":"Académie and TLFi support bin- plus French oculaire; model key/order needs reconciliation with already documented ocularis and mono- precedents."})
    out.write_text(json.dumps(receipt,sort_keys=True,ensure_ascii=False,indent=2)+"\n")
    print(len(output))
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("base","blockers","routes","source","en","es","out"):p.add_argument("--"+n,type=Path,required=True)
    run(**vars(p.parse_args()))
