"""Check explicitly named donor, exact archive reading, and each ancient derivation edge."""
from argparse import ArgumentParser
from hashlib import sha256
from html import unescape
from pathlib import Path
import json,re
from inventory_model_frequency_scopes import digest,dump
from reopen_classical_model_chains import E,H,LS_PIN,LS_URL,latin
from reconcile_serial_history_and_sense_specific_French_sources import retrieve
from verify_english_gcide_first_models import load

# Formation can finish at a historically proven substantive prefix or at a
# transparent root suffix. The modern receiving-language suffix is not used.
TABLE=(
("9274","port","déportation","deportation","deportatio","déportation, exil","de-","prefix:away:de",(("deportatio",None,"deporto"),("deporto","n13211","de-porto"))),
("5607","jac","injection","инъекция","injectio","au sens méd. en b. latin","in-","prefix:direction:in",(("iniectio",None,"inicio"),("inicio","n23465","in-jacio"))),
("4370","flu","affluence","au propre et au figuré","affluentia","voir affluer","ad-","prefix:direction:ad",(("affluentia",None,"affluo"),("affluo","n1494","af-fluo"))),
("10994","spec","spectre","призрак","spectrum","apparitions","-trum","latin-pivot:spectrum",(("spectrum","n44935","specio"),)),
("8367","nutr","nutriment","питательное вещество","nutrimentum","nourriture, aliment","-mentum","latin-pivot:nutrimentum",(("nutrimentum","n31511","nutrio"),)),
("11166","st","stabilité","Caractère de ce qui est stable","stabilitas","dér. de stabilis","-bilis","latin-pivot:stabilis",(("stabilitas","n45207","stabilis"),("stabilis","n45206","sto,"))),
("3165","cred","crédulité","croire sur un fondement","credulitas","croit trop facilement","-ulus","latin-pivot:credulus",(("credulitas","n11526","credulus"),("credulus","n11527","credo,"))),
)
def ascii_space(a):
    return " ".join(unescape(re.sub("<[^>]+>"," ",a)).split())

def run(w,cache,ls):
    if digest(ls)!=LS_PIN:raise ValueError("unrecognized classical dictionary version")
    history=retrieve(w,cache)
    cues=load(w,"fr-tlfi-audited-exact-formation-cues.full","output_sha256")
    witness={i:r for r in cues for i,f in r["scope_loci"]}
    archive={x["scope"]:x for x in load(w,"integrated-model-scope-evidence","scope_sha256")}
    need={head for *_,v in TABLE for head,id,parent in v}
    ancient={}
    for p in E.finditer(ls.read_bytes()):
        e=p[0];m=H.search(e)
        if not m:continue
        head=latin(unescape(m[1].decode())).replace("-","")
        if head in need:
            lead=re.split(rb"<sense\b",e,maxsplit=1)[0]
            explicitly_declared_ancestors=re.findall(rb"<etym(?:\s[^>]*)?>(.*?)</etym>",e,re.S)
            ancient.setdefault(head,[]).append((p[1].decode(),e,lead+b" "+b" ".join(explicitly_declared_ancestors)))
    out=[]
    for short,f,word,gloss,donor,scope_marker,piece,m,route in TABLE:
        i="et11:membership:"+short
        a=archive[i];url,h,b,pos=history[i];r=witness[i]
        key=f"stage643:model:{f}:fr:{m}"
        if (a["word"],a["family"],a["language"],a["authority"])!=(word,"et11:family:"+f,"fr","exact_confirmed_archive_scope") or gloss not in a["gloss"] or a["documented_model"] not in (None,key):
            raise ValueError(("archive reading drift",word))
        if not re.search(r"Empr\. au lat\. (?:\w+\. )?"+donor+r"\b",b) or scope_marker not in b:
            raise ValueError(("immediate donor or archived meaning clause not found",word))
        rows=[k for k in r["reviewed_clues"] if k["type"]=="historical_latin_clue" and latin(k["donor"])==route[0][0] and not k["local_alternative_hypothesis"]]
        if len(rows)!=1:
            raise ValueError(("ambiguous role of classical donor",word,rows))
        q=[]
        for head,pin,mark in route:
            matches=[]
            for p,e,first in ancient[head]:
                if (pin is None or p==pin) and latin(mark) in latin(ascii_space(first.decode())):
                    matches.append([p,sha256(e).hexdigest(),head,mark])
            if len(matches)!=1:raise ValueError(("first formation not recoverable from exact unique Latin entry",word,head,matches))
            q+=matches
        if rows[0]["classical_source_locus"]!=q[0][:2]:raise ValueError(("source proof must be the named donor entry",word))
        out.append(dict(archive_id=i,family=a["family"],language="fr",word=word,lexeme=a["lexeme"],sense=a["sense"],exact_archive_POS=pos,
            first_component=piece,stable_model=key,reference=[[url,h],[LS_URL,q]],decision_reason="The exact French reading names the donor, and explicit older source links reach the root's independent formation.",
            no_membership_changed=True,model_pool_closed=False,production_changed=False))
    path=w/"french-classical-formation-frontier-reconciled.jsonl.gz"
    r=dict(new_exact_French_scope_histories=len(out),production_changed=False,output_sha256=dump(path,out))
    (w/"french-classical-formation-frontier-reconciled-receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
    print(r)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","cache","lewis"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args();run(a.work,a.cache,a.lewis)
