"""Prove named first branches for editorially identified German archival readings."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
from lxml import html
import json,re
from inventory_model_frequency_scopes import dump,digest
from verify_english_gcide_first_models import load
from reopen_classical_model_chains import E,H,LS_URL,LS_PIN,latin

# Targeted editorial clauses, with the exact recipient sense checked separately.
RULES={
 "4418":("Formation","form","формирование","noun","-atio","latin-pivot:formatio","n18573",("lat. formātio","Gestaltung, Bildung"),"https://www.duden.de/rechtschreibung/Formation"),
 "4422":("Reform","form","transformation et amélioration","noun","re-","prefix:back:re","n40829",("planmäßige Umgestaltung","nach lat. reformāre"),None),
 "4425":("Information","form","информация","noun","in-","prefix:direction:in","n23273",("Information f.","lat. īnformātio","aus lat. īnformāre"),None),
 "4426":("formulieren","form","to put into words","verb","-ula","latin-pivot:formula","n18602",("in Worte fassen","aus frz. formuler","lat. formula entsprechend"),None),
 "8820":("Pendel","pend","hin- und herschwingt","noun","-ulus","latin-pivot:pendulus","n34486",("hin- und herschwingt","dem substantivierten Neutrum von lat. pendulus"),"https://www.duden.de/rechtschreibung/Pendel"),
 "8824":("Kompensation","pend","возмещение","noun","con-","prefix:together:con","n9569",("Kompensation f.","lat. compēnsātio","aufwiegen, ausgleichen"),None),
 "8826":("kompensieren","pend","возмещать; зачитывать","verb","con-","prefix:together:con","n9569",("aufwiegen, ausgleichen, aufrechnen","lat. compēnsāre"),None),
 "9961":("Korrektur","reg","Berichtigung eines Textes","noun","con-","prefix:intensive:con","n11292",("Korrektur f.","Verbesserung und Durchsicht der Druckbogen","mlat. correctura"),None),
 "9964":("Erektion","reg","Reaktion des Schwellkörpers","noun","ex-","prefix:out:ex","n16132",("medizin.","Erektion f.","lat. ērēctio","lat. regere","ex-"),"https://www.duden.de/rechtschreibung/Erektion"),
}
EXPLICIT_HOLDS={
 "8823":"Do not infer the modern chemical suspension reading from a technical literal history without the direct source-role check.",
 "9966":"One exact shared ancestor is plausible; the editorial word-formation path itself is presented as possible.",
 "4419":"Separate German Format from the owner's scope-specific French format decision; the exact German lexical first event needs its own review.",
}
def run(w,cache,ls):
    if digest(ls)!=LS_PIN:raise ValueError("Latin source changed")
    need={x[6] for x in RULES.values()};nodes={}
    for b in E.finditer(ls.read_bytes()):
        i=b[1].decode()
        if i in need:nodes[i]=dict(entry=i,word=H.search(b[0])[1].decode(),locus_sha256=sha256(b[0]).hexdigest())
    a={r["scope"]:r for r in load(w,"integrated-model-scope-evidence","scope_sha256")}
    r=[]
    for i,(word,f,g,pos,c,sub,anc,quotes,document) in RULES.items():
        k="et11:membership:"+i;t=a[k];m=f"stage643:model:{f}:de:{sub}"
        if (t["language"],t["word"],t["family"],t["authority"])!=("de",word,"et11:family:"+f,"exact_confirmed_archive_scope") or g not in t["gloss"] or t["role"]=="base" or t["documented_model"] not in (None,m):
            raise ValueError(("different archival German lexical scope",i))
        u="https://www.dwds.de/wb/etymwb/"+word
        p=cache/(sha256(u.encode()).hexdigest()+".html");raw=p.read_bytes();d=html.fromstring(raw)
        x=d.xpath('//*[contains(concat(" ",normalize-space(@class)," ")," etymwb-entry ")]')
        pats=[" ".join(y.text_content().split()) for y in x if y.text_content().strip()]
        proof=[(n,v) for n,v in enumerate(pats) if all(pattern in v for pattern in quotes)]
        if len(proof)!=1:raise ValueError(("Pfeifer names an ambiguous or different editorial lexical role",i,quotes))
        n,v=proof[0];refs=[[u,sha256(raw).hexdigest(),n,sha256(v.encode()).hexdigest()],[LS_URL,nodes[anc]]]
        if document:refs.append(document)
        r.append(dict(archive_id=k,word=word,language="de",family=t["family"],lexeme=t["lexeme"],sense=t["sense"],exact_archive_POS=pos,
             first_component=c,stable_model=m,reference=refs,decision_reason="German editorial history names the earlier lexical role and the archival use, verified against the original Latin anchor.",
             membership_unchanged=True,frequency_transferred=False,production_changed=False))
    n="pfeifer-independent-named-branch-recoveries"
    p=dict(exact_editorial_German_histories=len(r),source_role_types=dict(Counter(q["stable_model"].split(":",4)[-1].split(":")[0] for q in r)),
         cautioned_lexical_rows=EXPLICIT_HOLDS,output_sha256=dump(w/(n+".jsonl.gz"),r),production_changed=False)
    (w/(n+"-receipt.json")).write_text(json.dumps(p,sort_keys=True,indent=2)+"\n");print(p)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","cache","lewis"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.cache,a.lewis)
