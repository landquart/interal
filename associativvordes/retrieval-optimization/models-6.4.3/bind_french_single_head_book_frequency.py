"""Reconcile French book noun IPM where both full dictionary views isolate one head."""
from argparse import ArgumentParser
import csv,gzip,json,re
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal,ROUND_HALF_UP
from hashlib import sha256
from pathlib import Path
from inventory_stage643_exact_remaining_work import locked
from inventory_model_frequency_scopes import BASE_LOCK,digest,dump,sql
from reconcile_french_prefix_pool import LEXBOOK,LEX_LOCK
from review_frequency_model_frontier import recalc

LABEL="french-single-head-original-book-frequency"
MODERN="224fce45865bad43c4f43f11d0f6fc84e044ffda8407c549609639cfc7d38cc7"
NATIVE="33c7b73bc11d2533c9c0e0be6484ded76bd9ff29337065f2070b4f1b7d2e4f3c"
BURL="https://openlexicon.fr/datasets-info/Lexique383/README-Lexique.html"
CASES={
 "3562":("dentifrice","средство для чистки зубов",35635,"1.28",
     (7035,"4f74067b20110f0b31ee70c65d3f3b61b11411eb580d9cbd48162d387fd46dad",["toothpaste"]),
     (286538,"fea4bc5111ea347b274fe4fe858e001a3be08c685c38284c35931077748849ce",["Préparation servant à nettoyer les dents."])),
 "297":("pédalage","Action de pédaler.",103212,"0.14",
     (300950,"abaf8bce94e51cf9e21ca94bb3dd3e9960b57b82077062d790e694800fc552c4",["the action or the result of pedalling"]),
     (1491587,"0d190ffa665ea3ad20ff3e219920d939c74f4e5653b5a0a973ebe12cfd7c617e",["Action de pédaler."])),
 "12628":("vivarium","виварий",136181,"0.41",
     (67574,"bdfda08567b2f5dc87a6d1cf0b0dab95b4a944d38dfb6b63d152a71b581639b8",["vivarium"]),
     (1797836,"4eae743e7804c374bafa20390e3b8b6aae6448de808eac6b08206b8a79da2d38",["Endroit où l’on garde et on élève des petits animaux vivants en tentant de reconstituer leur biotope."])),
}

def scan(path,pin,rows,wanted):
    if digest(path)!=pin:raise ValueError("fixed dictionary edition changed")
    regex=re.compile(rb'"word"\s*:\s*"(?:'+b'|'.join(re.escape(x.encode()) for x in sorted(wanted))+b')"')
    out=defaultdict(list)
    with gzip.open(path,"rb") as f:
        for i,b in enumerate(f,1):
            if not regex.search(b):continue
            r=json.loads(b);key=r.get("word")
            if key not in wanted or r.get("lang_code")!="fr" or r.get("pos")!="noun":continue
            senses=[q["glosses"] for q in r["senses"] if q.get("glosses") and not q.get("form_of") and not q.get("alt_of")]
            if senses:out[key].append((i,sha256(b).hexdigest(),senses))
    if i!=rows:raise ValueError("incomplete dictionary scan")
    return out

def run(w,base,repo,original,modern,native):
    if (digest(base),digest(original))!=(BASE_LOCK,LEX_LOCK):raise ValueError("changed base or Lexique source")
    cfg={r["id"]:r for r in json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"]}
    if digest(repo/"frequency lists"/LEXBOOK)!=cfg[LEXBOOK]["sha256"]:raise ValueError("approved book source pin changed")
    nm="integrated-model-scope-evidence"
    archive={r["scope"]:r for r in locked(w,nm+".jsonl.gz",nm+"-receipt.json","scope_sha256")}
    words={c[0] for c in CASES.values()}; originals=defaultdict(list)
    with original.open(encoding="utf8",newline="") as src:
        for i,r in enumerate(csv.DictReader(src,delimiter="\t",quoting=csv.QUOTE_NONE),2):
            word=r["lemme"]
            if word in words and r["ortho"]==word and r["islem"]=="1":
                originals[word].append((i,r["cgram"],Decimal(r["freqlemlivres"])))
    if i!=142695:raise ValueError("incomplete original Lexique snapshot")
    with ThreadPoolExecutor(2) as p:
        x=p.submit(scan,modern,MODERN,404127,words)
        y=p.submit(scan,native,NATIVE,7497189,words)
        current,fr=x.result(),y.result()
    out=[]
    with sql(base) as db:
        for i,(word,gloss,line,val,enloc,frloc) in CASES.items():
            n="et11:membership:"+i; a=archive[n]
            if (a["language"],a["word"],a["gloss"],a["authority"])!=("fr",word,gloss,"exact_confirmed_archive_scope") or not a["documented_model"]:
                raise ValueError("wrong exact existing French lexical scope")
            if current[word]!=[(enloc[0],enloc[1],[enloc[2]])] or fr[word]!=[(frloc[0],frloc[1],[frloc[2]])]:
                raise ValueError("dictionary views must have a single noun head and single ordinary reading")
            approved=Decimal(val)
            book=originals[word]
            if [r for r in book if r[1]=="NOM"]!=[(line,"NOM",approved)] or len({r[1] for r in book})!=len(book):
                raise ValueError("original book table does not isolate a unique noun POS entry")
            sumipm=sum((r[2] for r in book),Decimal(0)).quantize(Decimal(".000001"),rounding=ROUND_HALF_UP)
            raw,=db.execute("SELECT payload FROM spelling_frequency WHERE language='fr' AND word=? AND mode='exact'",(word,)).fetchone()
            observed=[];allocated=False
            for z in json.loads(raw)["observations"]:
                s=z["source"];hi=None if any(x["match"]!="exact" for x in z["hits"]) else z["upper_IPM"];lo=0
                if s==LEXBOOK:
                    prev=[Decimal(str(t["ipm"])) for t in z["hits"] if t["spelling"]==word and t["match"]=="exact"]
                    if prev!=[sumipm] or approved<=0 or sumipm<approved:raise ValueError("book noun subtotal does not reproduce the approved spelling")
                    lo=hi=float(approved);allocated=True
                observed.append(dict(source=s,ipm=[lo,hi]))
            if not allocated:raise ValueError("typed book source not in approved order")
            F,weight=recalc(observed,cfg)
            if not (F[0]>0 and F[0]<=F[1]):raise ValueError("invalid lower frequency evidence")
            out.append(dict(scope=n,language="fr",family=a["family"],word=word,lexeme=a["lexeme"],sense=a["sense"],
                first_component=a["documented_first_component"],model=a["documented_model"],F=F,weighted_ipm=weight,ipm_by_source=observed,
                reference=[BURL,[MODERN,enloc[0],0,enloc[1]],[NATIVE,frloc[0],0,frloc[1]]],
                exact_book_noun_ipm=float(approved),original_book_lemma_POS_rows=[[j,k,str(v)] for j,k,v in book],
                no_specific_sense_frequency_allocated=True,final_representative=None,production_changed=False))
    rc=dict(exact_corpus_lexical_head_frequency_intervals=len(out),withheld_native_polysemy_guard=["pacification"],
        source_pins_required=True,only_one_source_allocates_by_POS=True,positive_sense_frequency_asserted=False,production_changed=False,
        output_sha256=dump(w/(LABEL+".jsonl.gz"),out))
    (w/(LABEL+"-receipt.json")).write_text(json.dumps(rc,sort_keys=True,indent=2)+"\n")
    print(rc)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","base","repo","original","modern","native"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    run(a.work,a.base,a.repo,a.original,a.modern,a.native)
