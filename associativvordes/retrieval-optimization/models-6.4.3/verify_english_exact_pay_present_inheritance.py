"""Attest four exact English developmental readings, not adjacent homonyms."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from inventory_stage643_exact_remaining_work import locked
from inventory_model_frequency_scopes import digest,dump
from reopen_classical_model_chains import E,H,LS_PIN,LS_URL,latin
from verify_manufactura_recipient_cohort import editorial

LABEL="english-exact-pay-present-inheritance"
ED={
 "8813":("pend","pension","noun",0,
  "An annuity paid regularly as benefit due to a retired employee, serviceman etc. in consideration of past services, originally and chiefly by a government but also by various private pension schemes.",
  "dacdb91f2ea53ef9e9b2c71e92e776ce9df0a69188fda96bbf9a251bce7a2030",
  ("paid regularly as a retirement benefit","from Latin pēnsiō","pendere, to weigh, pay"),
  ("n34536","n34485"),"pensio_deverbal_nominalization","latin-pivot:pensio",
  "Retirement payment continues the paying branch of pensio derived from pendo, not the lodging sense or the unrelated assignment of a hanging adjective."),
 "11145":("st","instant","adj",3,"Present; current; extant.",
  "6de487e5993b39e2d5a799cc86caf65bf769fad0f6e3336e239170da4222fe94",
  ("Now under consideration; present","present participle of īnstāre","stāre, to stand"),
  ("n23952","n23989"),"in-","prefix:direction:in",
  "The present/current adjective continues Latin instans on the in-sto branch, not the immediate adjective or modern time-unit noun; the existing in-sto prefix key represents the first formation."),
 "5290":("hered","hereditary","adj",0,"Passed on as an inheritance, by last will or intestate.",
  "8247538d4504a08094598b6d41821027aed90c6101683e0e09922ea15bc0c699",
  ("Descending from an ancestor to a legal heir","from Latin hērēditārius","from hērēditās, inheritance"),
  ("n20522","n20523","n20528"),"-itas:denominal_inheritance_noun","latin-pivot:hereditas",
  "The legal adjective continues hereditarius from hereditas, explicitly derived from heres; the later adjective suffix does not replace the first nominal model."),
 "5294":("hered","heritage","noun",0,"An inheritance; property that may be inherited.",
  "7833efc3dd4e5d3ae69ee7f769a53d68226a4208973c4b135a6f13ca8c51c238",
  ("Property that is or can be inherited","from eritier, heir","Medieval Latin hērēditārius"),
  ("n20528","n20522","n20523"),"-itas:denominal_inheritance_noun","latin-pivot:hereditas",
  "The owner's previously admitted property sense is distinguished from cultural heritage. The editorial route via Old French eritier and medieval hereditarius leads to documented classical hereditas from heres; the later French ending is not the first formation."),
}
LAT={
 b"n34536":("pensio", b'<etym>pendo;', b'<hi rend="ital">a paying</hi>'),
 b"n34485":("pendo", b'<hi rend="ital">to weigh</hi>', b'<hi rend="ital">to pay</hi>'),
 b"n23952":("instans", b'v. insto <sense'),
 b"n23989":("in-sto", b'id="n23989.16"', b'<hi rend="ital">Present.</hi>'),
 b"n20522":("hereditarius",b'<etym>hereditas</etym>'),
 b"n20523":("hereditas",b'<etym>heres</etym>'),
 b"n20528":("heres",b'an heir'),
}

def run(w,native,source,ed):
    if digest(source)!=LS_PIN:raise ValueError("unapproved Latin edition")
    nodes={m[1]:m[0] for m in E.finditer(source.read_bytes()) if m[1] in LAT}
    if set(nodes)!=set(LAT):raise ValueError("historical nodes missing")
    for k,(form,*qs) in LAT.items():
        if latin(H.search(nodes[k])[1].decode())!=form or not all(q in nodes[k] for q in qs):
            raise ValueError(f"unverified original word or role: {k!r}")
    ids={"et11:membership:"+i for i in ED}
    dev={r["id"] for q in locked(w,"archival-model-scopes-4362.jsonl.gz","scope-intake-receipt.json","scope_sha256")
         for r in q["archive_scope_rows"] if r["id"] in ids and r["input_partition"]=="development"}
    if ids!=dev:raise ValueError("not exclusively development")
    arc={q["scope"]:q for q in locked(w,"integrated-model-scope-evidence.jsonl.gz","integrated-model-scope-evidence-receipt.json","scope_sha256") if q["scope"] in dev}
    nat={q["archive_id"]:q for q in locked(native,"classical-exact-model-route-evidence.jsonl.gz","classical-model-route-receipt.json","exact_route_sha256") if q["archive_id"] in dev}
    out=[]
    for i,(family,word,pos,slot,gloss,pin,cues,ancestry,component,tail,reason) in ED.items():
        key="et11:membership:"+i; a,r=nat[key],arc[key]
        reader="prior_owner_working_scope" if i=="5294" else "exact_confirmed_archive_scope"
        if (r["family"],r["language"],r["word"],r["gloss"],r["authority"])!=(
              "et11:family:"+family,"en",word,gloss,reader) or r["role"]=="base" or r.get("owner"):
            raise ValueError("exact archived recipient changed")
        pivot=a["classical_chain"][0]
        if (a["lexeme"],a["sense"],a["archived_pos"],a["native_locus"][2],pivot["entry"],pivot["byte_sha256"])!=(
              r["lexeme"],r["sense"],pos,slot,ancestry[0],sha256(nodes[ancestry[0].encode()]).hexdigest()):
            raise ValueError("exact native recipient or Latin identity changed")
        model=f"stage643:model:{family}:en:{tail}"
        if r["documented_model"] not in (None,model):raise ValueError("cannot displace documented model")
        modern=editorial(word+"-ah.html",pin,"https://ahdictionary.com/word/search.html?q="+word,cues,ed)
        out.append(dict(archive_id=key,language="en",word=word,family=r["family"],lexeme=r["lexeme"],sense=r["sense"],
           first_component=component,stable_model=model,
           reference=[modern,a["native_locus"],[LS_URL,[[k,sha256(nodes[k.encode()]).hexdigest()] for k in ancestry]]],
           decision_reason=reason,no_membership_or_frequency_transferred=True,production_changed=False))
    rc=dict(working_scope_count=len(out),new_memberships=0,frequencies_transferred=0,
        production_changed=False,output_sha256=dump(w/(LABEL+".jsonl.gz"),out))
    (w/(LABEL+"-receipt.json")).write_text(json.dumps(rc,sort_keys=True,indent=2)+"\n")
    print(rc)

if __name__=="__main__":
    p=ArgumentParser()
    for arg in ("work","native","source","editors"):p.add_argument("--"+arg,type=Path,required=True)
    a=p.parse_args()
    run(a.work,a.native,a.source,a.editors)
