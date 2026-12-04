"""Reproduce exact French Lexique book lemma/POS floors, not sense counts."""
from argparse import ArgumentParser
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import csv,gzip,json,math,re,sqlite3
from decimal import Decimal
from integrate_stage643_development_ledger import cap_from_base
from inventory_model_frequency_scopes import digest

BASE="dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1"
SOURCE="637ba37a767a66679c48371d673ece50cbf541b49a4e40e598963d4f3fbce52b"
SID="fr/lexique383.livres.lemma.cleaned_ipm6.json"
URL="https://openlexicon.fr/datasets-info/Lexique383/README-Lexique.html"
PACKETS={'stage643-french-wave07-editorial-models.json':'fc8263fc480109b60d0a1e180cc095b0556503496a92ce07274abfc7034c587b',
 'stage643-french-wave06-editorial-models.json':'fed4973f53864b0e2a5083d2bd79fffa7fe4bd82c013cf83cf8914fdc6751fbb'}
PINS={"supplement":("224fce45865bad43c4f43f11d0f6fc84e044ffda8407c549609639cfc7d38cc7",404127),
      "native":("33c7b73bc11d2533c9c0e0be6484ded76bd9ff29337065f2070b4f1b7d2e4f3c",7497189)}
CASES={
 'et11:membership:4517':('fragmenter','verb','VER',58824,'0.74','https://www.cnrtl.fr/definition/fragmenter','ca700fbda25472d036e236fb98fc5c516ac04697fcc0ac5206e4813b608db572','57640952b5fb22e444191c239d4b73dbb10a5ef6b316a92103c576ed76743f80'),
 'et11:membership:11723':('temporiser','verb','VER',127899,'0.74','https://www.dictionnaire-academie.fr/article/A9T0657','cdf07af3fc4fe82e9f168fe41dcd2d0a438d87560055daf7694f847dd5aab263','0fa6d1a60ebf6dadf954b15f6fe2df4d264f205c57ccf9a4fd4c6ad19d8742d8'),
}
WORD_POS={v[0]:v[1] for v in CASES.values()}

def scan(path,edition):
    pin,count=PINS[edition]
    if digest(path)!=pin:raise ValueError("dictionary edition drift")
    out=defaultdict(list)
    pat=re.compile(rb'"word"\s*:\s*"(?:'+b'|'.join(t.encode() for t in sorted(WORD_POS))+b')"',re.I)
    with gzip.open(path,"rb") as f:
        for i,b in enumerate(f,1):
            if not pat.search(b):continue
            n=json.loads(b);kw=n.get("word","").casefold()
            if kw not in WORD_POS or n.get("lang_code")!="fr" or n.get("pos")!=WORD_POS[kw]:continue
            slots=[(j,s["glosses"]) for j,s in enumerate(n["senses"]) if s.get("glosses") and not s.get("form_of") and not s.get("alt_of")]
            if slots:out[kw].append(dict(line=i,spelling=n["word"],pos=n["pos"],slots=slots,raw_sha256=sha256(b).hexdigest(),
                                         dictionary_sha256=pin,edition=edition))
    if i!=count:raise ValueError("dictionary census mismatch")
    return out

def run(work,base,supplement,native,lexique,blockers,out):
    if (digest(base),digest(lexique))!=(BASE,SOURCE):raise ValueError("database or original Lexique edition drift")
    b=gzip.decompress(blockers.read_bytes())
    if sha256(b).hexdigest()!="8ce0074a02948b4d34e2357cf64b2f14803a1394ca19b400bf4ea9adfa75381f":raise ValueError("archive blocker edit")
    eligible={s:r["model_keys"] for r in map(json.loads,b.splitlines())
               if r["language"]=="fr" and r["first_actual_blocker"]=="original_lexeme_frequency_unresolved"
               for s in r["scopes_awaiting_typed_frequency_proof"]}
    wd=work
    forms={}
    for filename,pin in PACKETS.items():
        p=wd/filename
        if digest(p)!=pin:raise ValueError("model packet drift")
        forms.update({r["scope"]:r for r in json.loads(p.read_bytes())["records"] if r["scope"] in CASES})
    raw=defaultdict(list)
    with lexique.open(encoding="utf-8",newline="") as f:
        for i,r in enumerate(csv.DictReader(f,delimiter="\t",quoting=csv.QUOTE_NONE),2):
            word=r["lemme"]
            if word in WORD_POS and r["ortho"]==word and r["islem"]=="1":
                raw[word].append((i,r["cgram"],Decimal(r["freqlemlivres"])))
    if i!=142695:raise ValueError("Lexique census mismatch")
    with ThreadPoolExecutor(2) as pool:
        a=pool.submit(scan,supplement,"supplement");b=pool.submit(scan,native,"native")
        su,nat=a.result(),b.result()
    rows=[]
    with sqlite3.connect(base.resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as db:
        for id,(word,pos,code,line,ipm,publisher,sh,nh) in CASES.items():
            r=forms[id]
            if r["documented_model"] not in eligible.get(id,[]):raise ValueError("exact head not pending")
            x=db.execute("select family,lexeme_id,sense_id,payload from archival_diagnostic where id=? and split='development' and status='derivative_working_only' and language='fr' and word=?",(id,word)).fetchone()
            if not x or x[:3]!=(r["family"],r["lexeme"],r["sense"]) or json.loads(x[3])["gloss"]!=r["gloss"]:
                raise ValueError("exact archived development identity changed")
            s,=su[word];n,=nat[word]
            if ((s["spelling"],n["spelling"],s["raw_sha256"],n["raw_sha256"])!=(word,word,sh,nh)
                or len(s["slots"])!=1 or len(n["slots"])!=1 or r["gloss"] not in s["slots"][0][1]):
                raise ValueError("dictionary views must have one matching POS head and one ordinary reading")
            a=dict(r["source"])
            if (s["dictionary_sha256"],s["line"],s["slots"][0][0],sh)!=(a["native_edition_sha256"],a["line"],a["slot"],a["raw_sha256"]):
                raise ValueError("exact model's attested reading drift")
            ipm=Decimal(ipm)
            if [x for x in raw[word] if x[1]==code]!=[(line,code,ipm)] or len({x[1] for x in raw[word]})!=len(raw[word]):
                raise ValueError("literal one-row POS proof changed")
            payload=db.execute("select payload from spelling_frequency where language='fr' and word=? and mode='exact'",(word,)).fetchone()
            p=json.loads(payload[0]); nrm=p["categories"]["normative"]; corp,=[o for o in p["observations"] if o["source"]==SID];o,=corp["hits"]
            if (o["spelling"],o["match"],nrm["sourceIds"])!=(word,"exact",[SID]) or not math.isclose(nrm["weight"],1/3,rel_tol=1e-12):
                raise ValueError("approved spelling row or weighting changed")
            if sum((a[2] for a in raw[word]),Decimal(0))!=Decimal(str(o["ipm"])) or ipm<=0:
                raise ValueError("original POS values do not reproduce the approved spelling")
            F=[nrm["weight"]*min(100,100*math.log1p(float(ipm))/math.log(301)),cap_from_base(p)]
            if not 0<F[0]<=F[1]<=100:raise ValueError("nonpositive or invalid proof interval")
            rows.append(dict(scope=id,family=r["family"],language="fr",word=word,lexeme=r["lexeme"],sense=r["sense"],
                model=r["documented_model"],first_component=r["documented_first_component"],F=F,typed_corpus_ipm=str(ipm),
                source=SID,source_sha256=SOURCE,publisher=publisher,lexical_head_review=[s,n],
                original_loci=[[j,k,str(v)] for j,k,v in raw[word]],frequency_is_lemma_not_specific_sense=True,working_only=True))
    packet=dict(model_packet_pins=PACKETS,source_url=URL,original_sha256=SOURCE,raw_original_replayed=True,rows=rows,
        production_changed=False,global_representative_certified=False,applied_to_experimental_registry=False,
        held={"numérologie":"Exact lemma has no positive books IPM.",
              "numérateur":"Exact lemma has no positive books IPM.",
              "acclamer":"Académie independently lists appointing with acclamation.",
              "salinité":"Technical quantitative value versus generic condition; no allocation without more exact evidence."})
    out.write_text(json.dumps(packet,sort_keys=True,ensure_ascii=False,indent=2)+"\n")
    print([(a["word"],a["F"]) for a in rows])

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","base","supplement","native","lexique","blockers","out"):p.add_argument("--"+x,type=Path,required=True)
    run(**vars(p.parse_args()))
