"""Reproduce English/Italian lexical lower bounds, never sense frequencies."""
from argparse import ArgumentParser
from collections import defaultdict
from hashlib import sha256,file_digest
from pathlib import Path
import gzip,json,sqlite3,re,math
from integrate_stage643_development_ledger import cap_from_base

BASE="dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1"
MODEL="6e3eeb79db46ed3b14c0b854d9f0425557bd729e687cda434917a26a6f9a16f1"
CFG="d1a0777c5318b35992b60413cf43de203e3f1b7b709b1f3d5e7c5ca769cdee79"
PINS={"en":("4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99",None),
      "it":("edfb787898b80c6ed20db5601741c8d42ad6f59c1c618e396ab34c702a448b63",624122),
      "it-native":("075c981ca609a66d62471b9484b612b3269843aa6790806acd4bbb7615811d80",805088)}
CASES={
    "9134":("en","compose","verb"),"9137":("en","expose","verb"),
    "7731":("it","ammonire","verb"),"7737":("it","ammonimento","noun"),
    "2706":("it","civilizzazione","noun"),"2707":("it","civilizzare","verb"),
}
IDS={"en":"en/sorted.uk.lemma.unigrams.cleaned_recommended_min100_ipm6.json",
     "it":"it/sorted.it.lemma.unigrams.cleaned_recommended_min100_ipm6.json"}

def pin(p,d):
    with p.open("rb") as f:
        if file_digest(f,"sha256").hexdigest()!=d: raise ValueError(f"{p.name}: wrong edition")

def scans(path, edition, words):
    p,n=PINS[edition];pin(path,p)
    positions=defaultdict(list)
    rex=re.compile(rb'"word"\s*:\s*"(?:'+b'|'.join(w.encode() for w in sorted(words))+b')"',re.I)
    with gzip.open(path,"rb") as src:
        for i,b in enumerate(src,1):
            if not rex.search(b):continue
            r=json.loads(b);w=r.get("word","").casefold()
            if w not in words or r.get("lang_code")!=edition.split("-")[0]:continue
            ss=[(j,s["glosses"]) for j,s in enumerate(r["senses"]) if s.get("glosses") and not s.get("form_of") and not s.get("alt_of") and s["glosses"]!=["definizione mancante; se vuoi, aggiungila tu"]]
            if ss:
                text=r.get("etymology_text",r.get("etymology_texts",[]))
                text=" ".join(text) if isinstance(text,list) else text
                positions[w].append(dict(line=i,sha256=sha256(b).hexdigest(),spelling=r["word"],pos=r["pos"],slots=ss,etymology=text))
    if n is not None and i!=n:raise ValueError("dictionary census mismatch")
    return positions

def run(base, approved, en, it, it_native, output):
    w=Path(__file__).resolve().parent
    mp=w/"stage643-reconciled-en-es-it-models.json"
    cfgpath=approved/"lock.json"
    for p,d in [(base,BASE),(mp,MODEL),(cfgpath,CFG)]:pin(p,d)
    cfg={a["id"]:a for a in json.loads(cfgpath.read_text())["sources"]}
    raw={}
    for l,source in IDS.items():
        p=approved/source.split("/")[-1]
        pin(p,cfg[source]["sha256"])
        if cfg[source]["category"]!="web" or cfg[source]["lemmatization"]!="native lemma unigrams":
            raise ValueError("corpus source differs from the accepted route")
        raw[l]=json.loads(p.read_bytes())
    all_heads={e:scans(path,e,{word for l,word,_ in CASES.values() if l==e.split("-")[0]} )
               for e,path in (("en",en),("it",it),("it-native",it_native))}
    forms={q["scope"]:q for q in json.loads(mp.read_text())["records"]}
    rows=[]
    with sqlite3.connect(base.resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as db:
        for key,(language,word,pos) in CASES.items():
            i="et11:membership:"+key;q=forms[i]
            exact=db.execute("select family,lexeme_id,sense_id,payload from archival_diagnostic where id=? and split='development' and status='derivative_working_only' and language=? and word=?",(i,language,word)).fetchone()
            if not exact or exact[:3]!=(q["family"],q["lexeme"],q["sense"]) or json.loads(exact[3])["gloss"]!=q["archived_gloss"]:
                raise ValueError("archive identity changed")
            loc=[]
            for e in (language,) if language=="en" else ("it","it-native"):
                h=all_heads[e].get(word,[])
                if not h and e=="it-native" and key=="7737":
                    continue # No substantive native article; exact supplemental reading retained in the English-edition host.
                if len(h)!=1 or h[0]["pos"]!=pos or h[0]["spelling"]!=word:
                    raise ValueError("competing word or POS head")
                if e!="it-native" and not h[0]["etymology"]:raise ValueError("single donor head unproved")
                loc.append({**h[0],"edition":e,"dictionary_sha256":PINS[e][0]})
            pin0,line0,slot0,hash0=q["native_locus"]
            if not any((h["dictionary_sha256"],h["line"],h["sha256"])==(pin0,line0,hash0) and (slot0,q["native_gloss"]) in h["slots"] for h in loc):
                raise ValueError("exact archived reading not attested")
            x=db.execute("select payload from spelling_frequency where language=? and word=? and mode='exact'",(language,word)).fetchone()
            data=json.loads(x[0]);source=IDS[language]; lane=[a for a in data["observations"] if a["source"]==source]
            lane,=lane; r,=lane["hits"]
            web=data["categories"]["web"]
            weight={"it":.5,"en":1/3}[language]
            if r["match"]!="exact" or r["spelling"]!=word or not r["ipm"]>0 or raw[language].get(r["rank"])!={word:r["ipm"]} or web["sourceIds"]!=[source] or not math.isclose(web["weight"],weight,abs_tol=1e-12):
                raise ValueError("approved corpus raw scope or weighting drift")
            lo=weight*min(100,100*math.log1p(r["ipm"])/math.log(301)); hi=cap_from_base(data)
            if not 0<lo<=hi<=100:raise ValueError("incompatible interval")
            rows.append(dict(scope=i,language=language,family=q["family"],word=word,lexeme=q["lexeme"],sense=q["sense"],
                model=q["documented_model"],first_component=q["documented_first_component"],F=[lo,hi],
                frequency_is_lemma_not_specific_sense=True,working_only=True,editorial=q["independent_dictionary"],
                source=source,source_sha256=cfg[source]["sha256"],rank=r["rank"],lower_ipm=r["ipm"],lexical_head_review=loc))
    r=dict(model_packet_sha256=MODEL,source_lock_sha256=CFG,applied_to_experimental_registry=False,rows=rows,
           production_changed=False,global_representative_certified=False,
           held_multiplied_POS_controls=["component","opponent","propose"],spanish_scope_not_in_this_batch=True)
    output.write_text(json.dumps(r,sort_keys=True,ensure_ascii=False,indent=2)+"\n")
    print([(a["word"],a["F"]) for a in rows])

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("base","approved","en","it","it-native","output"):p.add_argument("--"+x,type=Path,required=True)
    run(**vars(p.parse_args()))
