"""Verify retained body, continuity-breaking, and recluse readings from shared source batches."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from inventory_stage643_exact_remaining_work import locked
from inventory_model_frequency_scopes import digest,dump
from reopen_classical_model_chains import E,H,LS_PIN,LS_URL,latin
from verify_manufactura_recipient_cohort import editorial

LABEL="corporo-interruptus-solitas-exact-readings"
AH="https://ahdictionary.com/word/search.html?q="
CORP_OX=("corporation-ox.html","401ea5671d5a1cb5aadd1a06c5670b45c4c475c6a83a3d28107a6b7d24fb5d98",
 "https://www.oxfordlearnersdictionaries.com/definition/english/corporation",("from late Latin corporatio","corporare ‘combine in one body’","from corpus"))
# n11261 is a masculine noun redirect; adjective proof comes from n11264
# explicitly marked perfect participle, plus the independent current article.
CASES={
 "3028":("corp","corporation","noun",0,
  "A body corporate, created by law or under authority of law, having a continuous existence independent of the existences of its members, and powers and liabilities distinct from those of its members.",
  "9fa3d33940d34134b32c14603497b04a21211b996f8b22a98aa0e61bea479cb7",
  ("legal requirements to operate as a single person",),("n11258","n11264","n11268"),
  "-are:denominal_verb","latin-pivot:corporo",
  "The legal entity has a specific independently defined sense and an etymology through corporatio from the earlier verb corporo; the classical noun's religious sense is not copied into the modern scope."),
 "3029":("corp","corporate","adj",2,"Unified into one body; collective.",
  "208604660794683fff491dae4317f5c038de3a1f4abbac9a5aeacb8c610909c3",
  ("United or combined into one body; collective","past participle of corporāre","from corpus"),
  ("n11261","n11264","n11268"),"-are:denominal_verb","latin-pivot:corporo",
  "The collective adjective continues the Latin perfect participle of corporo, a verb documented from corpus. The separate Latin masculine noun redirect does not determine the English adjective's category."),
 "10059":("rup","interrupt","verb",1,"To divide; to separate; to break the monotony of.",
  "22de596cfb8bf9c49e68e7ec14a83d52ac2db30c09d554251daeab0fa97f8d56",
  ("To break the continuity or uniformity of","past participle of interrumpere","rumpere, to break"),
  ("n24449","n24446"),"inter-","prefix:between:inter",
  "The exact break-in-continuity verb continues interrumpo, with inter- preceding the later loan; the independently stored inter-family speech interruption is not assigned by this decision."),
 "10766":("sol","solitary","noun",0,"One who lives alone, or in solitude; an anchorite, hermit or recluse.",
  "611f6cd8db72421f8002c315b600e698c95760bc4a1469609b7a096f30c63205",
  ("A person who lives alone; a recluse","from Latin sōlitārius","from sōlitās, solitude","from sōlus, alone"),
  ("n44639","n44640","n44687"),"-itas:denominal_abstract_noun","latin-pivot:solitas",
  "The English recluse noun follows the adjective historically derived through solitas from solus, not the independent solitudo noun model and not solitary confinement."),
}
LAT={
 b"n11258":("corporatio",b'<etym>corporo</etym>'),
 b"n11261":("corporatus",b'<gen>m.</gen>'),
 b"n11264":("corporo",b'<etym>corpus</etym>',b'part. perf.</hi>',b'>corporatus Christus'),
 b"n11268":("corpus",b'body, substance'),
 b"n24449":("interruptus",b'v. interrumpo <sense'),
 b"n24446":("inter-rumpo",b'to break apart',b'to break off'),
 b"n44639":("solitarius",b'<etym>solus</etym>'),
 b"n44640":("solitas",b'<etym>solus</etym>',b'a being alone'),
 b"n44687":("solus",b'>alone</hi>'),
}
def run(w,native,source,ed):
    if digest(source)!=LS_PIN:raise ValueError("unapproved Latin edition")
    nodes={m[1]:m[0] for m in E.finditer(source.read_bytes()) if m[1] in LAT}
    if set(nodes)!=set(LAT):raise ValueError("historical nodes missing")
    for k,(form,*qs) in LAT.items():
        if latin(H.search(nodes[k])[1].decode())!=form or not all(q in nodes[k] for q in qs):
            raise ValueError(f"unverified original word or role: {k!r}")
    ids={"et11:membership:"+i for i in CASES}
    dev={r["id"] for q in locked(w,"archival-model-scopes-4362.jsonl.gz","scope-intake-receipt.json","scope_sha256")
         for r in q["archive_scope_rows"] if r["id"] in ids and r["input_partition"]=="development"}
    if ids!=dev:raise ValueError("not exclusively development")
    arc={q["scope"]:q for q in locked(w,"integrated-model-scope-evidence.jsonl.gz","integrated-model-scope-evidence-receipt.json","scope_sha256") if q["scope"] in dev}
    nat={q["archive_id"]:q for q in locked(native,"classical-exact-model-route-evidence.jsonl.gz","classical-model-route-receipt.json","exact_route_sha256") if q["archive_id"] in dev}
    out=[]
    for i,(family,word,pos,slot,gloss,pin,cues,ancestry,component,tail,reason) in CASES.items():
        k="et11:membership:"+i; a,r=nat[k],arc[k]
        if (r["family"],r["language"],r["word"],r["gloss"],r["authority"])!=(
              "et11:family:"+family,"en",word,gloss,"exact_confirmed_archive_scope") or r["role"]=="base" or r.get("owner"):
            raise ValueError("exact archived recipient changed")
        pivot=a["classical_chain"][0]
        if (a["lexeme"],a["sense"],a["archived_pos"],a["native_locus"][2],pivot["entry"],pivot["byte_sha256"])!=(
              r["lexeme"],r["sense"],pos,slot,ancestry[0],sha256(nodes[ancestry[0].encode()]).hexdigest()):
            raise ValueError("exact native recipient or Latin identity changed")
        model=f"stage643:model:{family}:en:{tail}"
        if r["documented_model"] not in (None,model):raise ValueError("cannot displace documented model")
        modern=editorial(word+"-ah.html",pin,AH+word,cues,ed)
        extra=[editorial(*CORP_OX,ed)] if i=="3028" else []
        out.append(dict(archive_id=k,language="en",word=word,family=r["family"],lexeme=r["lexeme"],sense=r["sense"],
           first_component=component,stable_model=model,
           reference=[modern,*extra,a["native_locus"],[LS_URL,[[p,sha256(nodes[p.encode()]).hexdigest()] for p in ancestry]]],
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
