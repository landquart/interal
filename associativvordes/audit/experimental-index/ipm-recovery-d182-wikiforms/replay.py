#!/usr/bin/env python3
"""Mass residual IPM recovery from pinned native corpora and explicit paradigms.

Only evidence-bearing source intervals; never assign sense counts or change
memberships, models, formulae, or source weights. Morphology is auxiliary, not
another frequency source. Complete native lists and filtered lists are distinct.
"""
import argparse,collections as C,csv,decimal,gzip,hashlib,io,json,lzma,math,re,sqlite3,sys,tarfile,unicodedata,zipfile
from pathlib import Path
from functools import lru_cache
D=decimal.Decimal
Q=D(".000001")
REPO=Path(__file__).resolve().parents[3]
CUTOFF=REPO/"associativvordes/audit/stage643-v181/ipm-cutoff-20261210"
# Script also supports an explicit repository root when checked out normally.
if not CUTOFF.is_dir():
    CUTOFF=Path(__file__).resolve().parents[2]/"stage643-v181/ipm-cutoff-20261210"
sys.path.insert(0,str(CUTOFF))
from apply_bounds import J,need,sha,apply,logical_hash,RANKS
PIN="b3de1effa529eccf952e046365f7c0b0f508f9f2c9300bf6e25dd6ec5de9ee61"
LEDGER="stage643_ipm_native_wikiforms_d182"
REV="d182-source-native-wikiform-envelope-v1"
LEIP="de/deu_lemma_rank_word_ipm_corrected.json"
LEIP_RAW="ea90ece2b164b47f5f9916d6d14a748b9ad87ab15111036b8710acc009d09505"
LEIP_WORDS="b3f172d9ce14752852e0eaefa4c472efe73a710725c0a9bac7ad7073cf22cb3c"
LEIP_APP="ff4cc4c96a64f4b66496b028c723527b6d54f749be30c46b8370af3425f7632a"
BNC="en/bnc-clean2.lemmatized_spacy_ipm6.json"
BNC_DOC="c1d7352198fdd0fb319b18218ba2796ed57605d2b6142d98a0301d74e6af3040"
SLR="es/es_wordlist.lemmatized_stanza_ipm6.json"
RUS="ru/hermit_2018_ru_full_lemmatized_pymorphy3_ipm6.json"
COR="es/corpes_xxi.lemma.cleaned_ipm6.json"
LIF="es/lifcach_1.1_all.lemma.cleaned_ipm6.json"
RNC="ru/rnc-orig.out.lpos-clean2-biwt.cleaned_ipm6.json"
RW="ru/ruwac.out.gz.lpos-clean2-biwt.cleaned_recommended_min100_ipm6.json"
LEXIQUE="fr/lexique383.livres.lemma.cleaned_ipm6.json"
LEXIK="fr/lexik.wikipedia.lemma.cleaned_ipm6.json"
DLEX="de/dlexdb.lemma.cleaned_ipm6.json"
MORPH={"noun":"N","adj":"ADJ","verb":"V","adv":"ADV"}
def ro(p):return sqlite3.connect(p.resolve().as_uri()+"?mode=ro&immutable=1",uri=True)
def nfc(w):return unicodedata.normalize("NFC",w).casefold()
def key(w):
    return "".join(c for c in unicodedata.normalize("NFKD",w.casefold()) if c.isalpha())
def up(n,den):return float((D(n)*1000000/D(den)).quantize(Q,rounding=decimal.ROUND_CEILING))
def add_up(v):return float(D(str(v)).quantize(Q,rounding=decimal.ROUND_CEILING))
def raw_member(root,spec):
    with zipfile.ZipFile(root/f"github-actions-artifact-{spec['artifact']}.zip") as z:
        b=z.read(spec["member"])
    need(hashlib.sha256(b).hexdigest()==spec["sha256"],"original source lock")
    return b
def proper_scope(c,i,l,w):
    scopes=c.execute("SELECT kind,id FROM ipm_scope WHERE lexeme_id=? ORDER BY kind,id",(i,)).fetchall()
    need(scopes,"canonical frequency scope missing")
    m=c.execute("SELECT id,sense_id,language,payload FROM membership WHERE lexeme_id=? ORDER BY id",(i,)).fetchall()
    if any(x[2]!=l for x in m):return None
    ids=sorted({x[1] for x in scopes}|{x[0] for x in m})
    pos=set();aliases=set();pins=[]
    for sid in ids:
        q=c.execute("SELECT payload FROM intake_identity WHERE id=?",(sid,)).fetchone()
        if q:
            z=json.loads(q[0])
            if (z.get("lexeme_id"),z.get("language"),z.get("word"))!=(i,l,w):return None
            if z.get("pos"):pos.add(z["pos"])
            for x in z.get("source_aliases",[]):
                if not isinstance(x,str) or not x.isalpha():return None
                aliases.add(x)
            pins.append([sid,hashlib.sha256(q[0].encode()).hexdigest()])
    for sid,se,ll,raw in m:
        z=json.loads(raw)
        if z.get("word")!=w or z.get("lexeme")!=i:return None
        if z.get("pos"):pos.add(z["pos"])
        pins.append([sid,hashlib.sha256(raw.encode()).hexdigest()])
    words={w}|aliases;editorial=False
    # Archive-only Cyrillic gloss in an explicitly scoped display label.
    # Preserve the literal label and ID. This is a separate lookup route.
    e=re.fullmatch(r"([^\s()]+) \(([^()]+)\)",w)
    if e and not m and not pins and all(x[0]=="archive" for x in scopes) and any("\u0400"<=ch<="\u04ff" for ch in e[2]) and e[1].isalpha():
        words={e[1]};editorial=True
        v=re.fullmatch(r"вариант ([A-Za-z]+)",e[2])
        if v:words.add(v[1])
    if not all(x.isalpha() for x in words):return None
    return dict(words=sorted(words),positions=sorted(pos),source_aliases=sorted(aliases),
                scope_pins=sorted(pins),archive_scopes=[list(x) for x in scopes],bound=bool(m),editorial_label=editorial)
def read_paradigms(root,locks,wanted):
    out={};audit={}
    for l,(lang,commit,blob) in sorted(locks.items()):
        p=root/lang
        size=p.stat().st_size
        h=hashlib.sha1(f"blob {size}\0".encode());h.update(p.read_bytes())
        need(h.hexdigest()==blob,"UniMorph git blob lock")
        matches=C.defaultdict(list);n=0
        with p.open(encoding="utf-8") as f:
            for j,line in enumerate(f,1):
                a=line.rstrip("\r\n").split("\t")
                if len(a)!=3:continue
                lemma,form,tag=a
                n+=1
                if nfc(lemma) in wanted[l]:
                    matches[nfc(lemma)].append([j,lemma,form,tag])
        out[l]=matches
        audit[l]=dict(repository="unimorph/"+lang,commit=commit,git_blob_sha=blob,sha256=sha(p),rows=n,
                      retained=sum(map(len,matches.values())),license="CC-BY-SA-3.0",role="auxiliary explicit inflection data; dependent on Wiktionary where applicable")
    return out,audit
def complete(l,p,rows):
    tags=[set(r[3].split(";")) for r in rows]
    if not tags:return False
    alltags=set().union(*tags)
    if p=="N":
        if l=="en":return "PL" in alltags
        if l in {"de","ru"}:
            cases={"NOM","GEN","DAT","ACC"}|({"INS"} if l=="ru" else set())
            return all(cases<=set().union(*(t for t in tags if num in t)) and (l!="ru" or any(num in t and ("ESS" in t or "LOC" in t) for t in tags)) for num in ("SG","PL"))
        return {"SG","PL"}<=alltags
    if p=="ADJ":
        if l=="en":return "CMPR" in alltags and "SPRL" in alltags
        if l in {"de","ru"}:
            cases={"NOM","GEN","DAT","ACC"}|({"INS"} if l=="ru" else set())
            return cases<=alltags and {"MASC","FEM","NEUT","SG","PL"}<=alltags
        return all(any({g,n}<=t for t in tags) for g in ("MASC","FEM") for n in ("SG","PL"))
    if p=="V":
        if l=="en":return {"PST","PRS","V.PTCP","3","SG"}<=alltags
        if l=="es":
            return {"NFIN","IND","SBJV","PRS","PST","V.PTCP","V.CVB","1","2","3","SG","PL"}<=alltags
    return False
def paradigm(l,scope,morph):
    if not scope or scope["source_aliases"]:return None
    rr=[];forms=set(scope["words"]);ps=set()
    for w in scope["words"]:
        rows=morph.get(nfc(w),[])
        if not rows:return None
        by=C.defaultdict(list)
        for r in rows:
            pos=r[3].split(";")[0]
            if pos in {"N","ADJ","V","ADV"}:by[pos].append(r)
        wanted={MORPH[p] for p in scope["positions"] if p in MORPH}
        # Unknown or unhandled POS remains unbounded rather than guessing.
        if scope["positions"] and not wanted:return None
        if wanted:
            if not wanted<=by.keys():return None
            by={p:by[p] for p in wanted}
        if not by or any(not complete(l,p,v) for p,v in by.items()):return None
        for p,v in by.items():
            ps.add(p)
            for r in v:
                # Reject multiword/nonalphabetic paradigms; a unigram envelope
                # is not evidence for a separable or periphrastic lexical head.
                if not key(r[2]) or any(c.isspace() for c in r[2]):return None
                rr.append(r);forms.add(r[2])
    keys={key(w) for w in forms}
    if not keys:return None
    prefix=min(keys)
    for k in keys:
        while not k.startswith(prefix):prefix=prefix[:-1]
    # The envelope includes every raw word beginning with the common
    # documented form prefix. It is not a family or derivational inference.
    if len(prefix)<4:return None
    return dict(forms=sorted(forms),keys=sorted(keys),prefix=prefix,positions=sorted(ps),rows=sorted(rr),scope="complete recorded grammatical paradigm; broad invariant-prefix upper envelope, not sense allocation")
# Locked original Wiktextract extracts; these are morphological evidence, not frequency sources.
WIKI={
15887999011:("206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1","34a2a4a4ca3e3d1a252a531c4ec6d74f75513af2e142d6f093d2cc49867ed20b",7194),
15888987561:("3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe","ed42a612b804c4722826b934c638c4c428585973d86f7ecab401e97052c8fd69",6859),
15889247612:("98bebfb8013064d23bc6f0981b64cd097f64e098c9e434ebb97684c9606cc2da","fc8a7c6a463176ee1256483ed1c32416bbc2118a3f0e0068a2be512e7603e461",9400),
15888429424:("5ff2c072f8099f2d2ce484bd6957bf179f046d2ad37bc36555edf8bb84cb5291","f0a387358d673d32223a02997357e770a69aa2b1a43915b63f3a72d92835bceb",24459)}
def read_wiki(root,wanted):
    import base64
    records=C.defaultdict(list);audit={}
    for aid,(original,outsha,nexpected) in sorted(WIKI.items()):
        h=hashlib.sha256();count=0;matched=0
        with zipfile.ZipFile(root/f"github-actions-artifact-{aid}.zip") as z:
            r=json.loads(z.read("receipt.json"))
            need(r["source_sha256"]==original if "source_sha256" in r else r["expected_original_sha256"]==original,"wiki original lock")
            with gzip.GzipFile(fileobj=z.open("records.jsonl.gz")) as s:
                for line in s:
                    h.update(line);count+=1;x=json.loads(line)
                    l=x["language"];word=x["word"]
                    if nfc(word) not in wanted.get(l,set()):continue
                    raw=base64.b64decode(x["raw_base64"]);need(hashlib.sha256(raw).hexdigest()==x["raw_sha256"] and x["source_sha256"]==original,"wiki raw record lock")
                    d=json.loads(raw);need(d["lang_code"]==l and nfc(d["word"])==nfc(word),"wiki identity")
                    records[l,nfc(word)].append(dict(artifact=aid,line=x["line"],sha256=x["raw_sha256"],pos=d.get("pos"),forms=d.get("forms",[]),tags=d.get("tags",[]),senses=[s.get("tags",[]) for s in d.get("senses",[])],form_of=any(s.get("form_of") for s in d.get("senses",[]))))
                    matched+=1
        need(count==nexpected and h.hexdigest()==outsha,"wiki extract lock")
        audit[str(aid)]=dict(source_sha256=original,records_sha256=outsha,records=count,matched=matched)
    return records,audit
def wiki_complete(l,p,forms):
    tags=[set(r.get("tags",[])) for r in forms]
    if not tags:return False
    alltags=set().union(*tags)
    if p=="noun":
        if l=="en":return "plural" in alltags
        if l in {"de","ru"}:
            cases={"nominative","genitive","dative","accusative"}|({"instrumental","prepositional"} if l=="ru" else set())
            return all(cases<=set().union(*(t for t in tags if num in t)) for num in ("singular","plural"))
        return "plural" in alltags
    if p=="adj":
        if l=="en":return {"comparative","superlative"}<=alltags
        if l in {"de","ru"}:
            cases={"nominative","genitive","dative","accusative"}|({"instrumental","prepositional"} if l=="ru" else set())
            return all(any({case,"singular",g}<=t for t in tags) for case in cases for g in ("masculine","feminine","neuter")) and all(any({case,"plural"}<=t for t in tags) for case in cases)
        return "plural" in alltags and "feminine" in alltags and any({"plural","feminine"}<=t for t in tags)
    if p=="verb":
        if l=="en":return {"past","present","participle","third-person"}<=alltags
        if l=="es":return {"indicative","subjunctive","present","past","future","gerund","participle","first-person","second-person","third-person","singular","plural"}<=alltags
    return False
def wiki_paradigm(l,scope,records):
    forms=set(scope["words"]);proof=[];positions=set()
    for w in scope["words"]:
        rr=[r for r in records.get((l,nfc(w)),[]) if r["pos"] in MORPH and not r["form_of"]]
        by=C.defaultdict(list)
        for r in rr:by[r["pos"]].append(r)
        wanted=set(scope["positions"])
        if wanted and (not wanted<=by.keys() or not wanted<=MORPH.keys()):return None
        if wanted:by={p:by[p] for p in wanted}
        if not by:return None
        for p,entries in by.items():
            if not any(wiki_complete(l,p,r["forms"]) for r in entries):return None
            positions.add(p)
            for r in entries:
                rows=[]
                for x in r["forms"]:
                    word=x.get("form","");tags=set(x.get("tags",[]))
                    if not word or tags&{"romanization","table-tags","inflection-template","class","auxiliary"}:continue
                    # Nonlexical analytic forms do not add single-token lexical occurrences.
                    if any(c.isspace() for c in word):
                        if tags&{"variant","alternative","alternative-form","canonical"}:return None
                        continue
                    if tags&{"variant","alternative","alternative-form","canonical","plural","singular","nominative","genitive","dative","accusative","instrumental","prepositional","masculine","feminine","neuter","present","past","future","participle","gerund","comparative","superlative","positive","imperative","infinitive","subjunctive","indicative","short-form"} and key(word):
                        forms.add(word);rows.append([word,sorted(tags)])
                if rows:proof.append(dict(artifact=r["artifact"],line=r["line"],record_sha256=r["sha256"],pos=p,forms=rows))
    keys={key(w) for w in forms}
    if not keys:return None
    prefix=min(keys)
    for k in keys:
        while not k.startswith(prefix):prefix=prefix[:-1]
    if len(prefix)<4:return None
    return dict(forms=sorted(forms),keys=sorted(keys),prefix=prefix,positions=sorted(positions),records=proof,scope="explicit Wiktextract recorded inflection inventory; shared prefix bounds only recorded scope")

def read_approved(path,expected,want):
    need(sha(path)==expected,"approved list lock")
    data=json.loads(path.read_bytes())
    hit=C.defaultdict(list)
    for rank,row in data.items():
        if isinstance(row,dict) and len(row)==1:
            w,v=next(iter(row.items()))
            if isinstance(v,(int,float)) and math.isfinite(v) and v>=0 and key(w) in want:hit[key(w)].append([rank,w,v])
        elif isinstance(row,dict) and isinstance(row.get("word"),str) and isinstance(row.get("ipm"),(int,float)) and key(row["word"]) in want:
            hit[key(row["word"])].append([rank,row["word"],row["ipm"]])
    return hit
def corpes(raw,want):
    heads={};formparents=C.defaultdict(set);formrows=C.defaultdict(list);counts=C.Counter();parent=None;mal=[]
    for j,line in enumerate(raw.decode("utf-8-sig").split("\n"),1):
        a=line.rstrip("\r").split("\t");k=a[0].strip().rstrip(".")
        if len(a)>=6 and k.isdigit():
            i=int(k);w=a[2].strip();t=a[4].strip();n=int(a[5])
            need(i not in heads and n>0,"CORPES rank")
            if len(a)!=9:need(t=="M","malformed lexical summary");mal.append(i)
            parent=i;heads[i]=[i,j,w,t,n]
            if key(w) in want:formparents[key(w)].add(i)
        elif parent and len(a)==9 and not any(a[k].strip() for k in (0,1,2)) and a[3].strip() and a[5].strip().isdigit():
            w=a[3].strip();n=int(a[5]);counts[parent]+=n
            if key(w) in want:formparents[key(w)].add(parent);formrows[key(w)].append([parent,j,w,a[4].strip(),n])
    need(set(heads)==set(range(1,116708)) and sum(r[4] for r in heads.values())==184108153 and sum(r[4]==1 for r in heads.values())==29172 and len(mal)==16,"full CORPES corpus mass and ranks")
    return heads,formparents,formrows,{i for i in heads if counts[i]!=heads[i][4]},dict(rows=116707,mass=184108153,hapax=29172,wrapped_numeral_summaries=mal,source="https://doi.org/10.17979/rlex.2024.30.11847",full_published_annotated_eligible_inventory=True)
def lifcach(raw,want):
    z=zipfile.ZipFile(io.BytesIO(raw));name="Sadowsky_&_Martinez_-_LIFCACH-1.1_ALL.csv"
    hits=C.defaultdict(list);mass=nrows=hap=0;den=None
    with z.open(name) as f:
        for j,a in enumerate(csv.reader(io.TextIOWrapper(f,encoding="cp1252")),1):
            if j==1:need(a[:4]==["Lemma","POS","Total occurences","Per million words"],"LIFCACH header");continue
            n=int(a[2].replace(",",""))
            if a[0]=="_ALL_":need(a[1]=="_ALL_","LIFCACH total");den=n;continue
            mass+=n;nrows+=1;hap+=n==1
            if key(a[0]) in want:hits[key(a[0])].append([j,a[0],a[1],n])
    need((mass,den,nrows,hap)==(451339902,451339902,844893,367601),"full LIFCACH annotated inventory")
    return hits,dict(rows=nrows,mass=mass,hapax=hap,source="https://sadowsky.cl/lifcach-es.html",full_published_annotated_inventory=True,isolated_wordform_tagger_not_contextual=True)
def raw_envelopes(source,a,manifest,jobs):
    """Count all native surface records under a documented prefix."""
    prefixes=C.defaultdict(set)
    for i,p in jobs.items():prefixes[p["prefix"][:4]].add(p["prefix"])
    hits=C.defaultdict(list)
    def row(j,w,n):
        k=key(w)
        for pre in prefixes.get(k[:4],()):
            if k.startswith(pre):hits[pre].append([j,w,n])
    mass=nrows=0
    if source==LEIP:
        need(sha(a.leipzig)==LEIP_RAW,"official Leipzig archive")
        with tarfile.open(a.leipzig,"r:gz") as t:
            stem="deu_mixed-typical_2011_1M"
            b=t.extractfile(f"{stem}/{stem}-words.txt").read()
        need(hashlib.sha256(b).hexdigest()==LEIP_WORDS,"Leipzig raw wordform lock")
        for j,line in enumerate(b.decode("utf-8").split("\n"),1):
            if not line: continue
            wid,w,n=line.split("\t");n=int(n);row(int(wid),w,n);mass+=n;nrows+=1
        need((nrows,mass)==(510064,7883994),"Leipzig original census")
        den=6434732
    elif source==SLR:
        b=raw_member(a.artifacts,manifest[source])
        with tarfile.open(fileobj=io.BytesIO(b),mode="r:gz") as t:
            data=json.load(t.extractfile("es_wordlist.json"))
        for j,(w,n) in enumerate(data.items(),1):row(j,w,n);mass+=n;nrows+=1
        need((nrows,mass)==(2976458,1030901626),"SLR21 full original census")
        den=972972054
    elif source==RUS:
        b=raw_member(a.artifacts,manifest[source]);den=0
        for j,line in enumerate(b.decode("utf-8").splitlines(),1):
            w,n=line.strip().rsplit(maxsplit=1);n=int(n);row(j,w,n);mass+=n;nrows+=1
            if w.lower().strip().isalpha() and len(w.lower().strip())<=45:den+=n
        need((nrows,den)==(1423050,152944432),"Russian original subtitle census")
    elif source==BNC:
        need(sha(a.bnc)==BNC_DOC,"original full BNC document wordforms")
        prev=None;group=0;first=0
        with lzma.open(a.bnc,"rb") as f:
            for j,line in enumerate(f,1):
                w,n,d=line.split();n=int(n);mass+=n;nrows+=1
                if w!=prev:
                    if prev is not None:need(w>prev,"BNC monotonic wordforms");row(first,prev.decode("utf-8"),group)
                    prev=w;first=j;group=0
                group+=n
            if prev is not None:row(first,prev.decode("utf-8"),group)
        need((nrows,mass)==(13183627,104778375),"full BNC original wordform census")
        den=95796123
    else:raise ValueError(source)
    return hits,den,dict(rows=nrows,mass=mass,denominator=den,full_native_surface_inventory=True)
def native_lemma(source,raw,want):
    hits=C.defaultdict(list);den=None
    if source in {RNC,RW}:
        nrows=mass=0
        with lzma.open(io.BytesIO(raw),"rt",encoding="utf8") as f:
            for j,line in enumerate(f,1):
                a=line.rstrip("\r\n").split("\t");w,sep,t=a[0].rpartition("_");n=int(a[1]);nrows+=1;mass+=n
                if sep and key(w) in want:hits[key(w)].append([j,w,t,n])
        need((nrows,mass)==((55425,66577252) if source==RNC else (493246,1581955656)),"native Russian source census")
        den=64241339 if source==RNC else 1464816263
    elif source==LEXIQUE:
        groups={};wantedgroups=set();loci=C.defaultdict(list)
        for j,a in enumerate(csv.DictReader(io.StringIO(raw.decode("utf-8-sig")),delimiter="\t"),2):
            k=(a["lemme"],a["cgram"]);v=D(a["freqlemlivres"].replace(",","."))
            if k in groups:need(groups[k]==v,"Lexique repeated lemma view")
            groups[k]=v
            for w in (a["lemme"],a["ortho"]):
                if key(w) in want:loci[key(w)].append([j,*k,str(v)])
        for k,rr in loci.items():
            distinct={(r[1],r[2]):r for r in rr}
            hits[k]=list(distinct.values())
        nrows=len(groups);mass=None
    elif source==LEXIK:
        nrows=0;mass=None
        with gzip.open(io.BytesIO(raw),"rt",encoding="utf8",newline="") as f:
            for j,a in enumerate(csv.DictReader(f,delimiter="\t"),2):
                v=a["freq_wikipedia"].strip()
                if not v:continue
                nrows+=1;w=a["lemme"]
                if key(w) in want:hits[key(w)].append([j,w,a["upos"],str(D(v.replace(",",".")))])
    elif source==DLEX:
        nrows=mass=0
        f=io.StringIO(raw.decode("utf8"));h=f.readline().split("\t")
        need(h[:4]==["lem_cit","lem_len","lem_freq_abs","lem_freq_nor"],"Dlex header")
        for j,line in enumerate(f,2):
            r=line.rstrip("\r\n").rsplit("\t",7);n=int(r[2]);mass+=n;nrows+=1
            if key(r[0]) in want:hits[key(r[0])].append([j,r[0],r[2],r[3]])
        need(mass==122322977,"Dlex count mass");den=mass
    else:raise ValueError(source)
    return hits,den,dict(rows=nrows,mass=mass,denominator=den,absence_never_imputed=True)
def native_value(s,rows,den):
    if s in {RNC,RW}:return up(sum(r[3] for r in rows),den)
    if s==DLEX:return up(sum(int(r[2]) for r in rows),den)
    return add_up(sum((D(r[3])+D(1).scaleb(min(0,D(r[3]).as_tuple().exponent)) for r in rows),D(0)))
def build(a):
    parent=json.loads(a.parent.read_text())
    need(parent["output_sha256"]==sha(a.base) and parent["logical_delta_sha256"]==PIN,"D182 physical parent")
    manifest=json.loads(a.manifest.read_text())
    a.out.mkdir(parents=True,exist_ok=False)
    stats=C.defaultdict(C.Counter);jobs={};by_source=C.defaultdict(list);wanted=C.defaultdict(set)
    with ro(a.base) as c:
        need(logical_hash(c,{"ipm_lexeme","ipm_lexeme_source","binding","stage643_frequency_replay","stage643_membership_ipm","direct_preferred_model","stage643_current_recorded_pool",*RANKS,"stage643_ipm_native_paradigm_d182"})==PIN,"D182 logical parent")
        cfg={s:h for s,h in c.execute("SELECT id,sha256 FROM ipm_source")}
        need(len(cfg)==23 and cfg[LEIP]==LEIP_APP,"approved list roster")
        query="""SELECT a.lexeme_id,a.source_id,a.language,a.word,a.ipm_lower,a.ipm_upper,a.lexical_point_ipm,a.state,a.evidence,b.payload FROM ipm_lexeme_source a LEFT JOIN stage643_ipm_rescan b USING(lexeme_id,source_id) WHERE a.ipm_upper IS NULL ORDER BY a.lexeme_id,a.source_id"""
        residual=list(c.execute(query))
        need(len(residual)==2561,"canonical unresolved census")
        for i,s,l,w,lo,hi,pt,st,ev,ob in residual:
            stats[s]["prior_unknown"]+=1
            if json.loads(ev).get("conflicts") or pt is not None or not ob:
                stats[s]["held_conflict_or_missing_observation"]+=1;continue
            ob=json.loads(ob);need(ob["source_sha256"]==cfg[s],"rescan lock")
            scope=proper_scope(c,i,l,w)
            if scope is None:stats[s]["held_scope_or_spelling"]+=1;continue
            if ob.get("variant_rows") or ob.get("exact_rows"):
                stats[s]["held_unreconciled_prior_rows"]+=1;continue
            q=dict(lexeme=i,source=s,language=l,word=w,prior=[lo,hi,pt,st],scope=scope,observation=ob)
            jobs[i,s]=q;by_source[s].append(q)
            wanted[l].update(nfc(x) for x in scope["words"])
    morphology,morph_audit=read_paradigms(a.morph,json.loads(a.morph_lock.read_text()),wanted)
    wiki,wiki_audit=read_wiki(a.artifacts,wanted)
    pmap={}
    for k,q in jobs.items():
        pmap[k]=wiki_paradigm(q["language"],q["scope"],wiki) or paradigm(q["language"],q["scope"],morphology[q["language"]])
    patch=[];audits={}
    for s,qs in sorted(by_source.items()):
        l=qs[0]["language"];source_sha=LEIP_RAW if s==LEIP else manifest[s]["sha256"]
        want={key(w) for q in qs for w in q["scope"]["words"]}
        for q in qs:
            p=pmap[q["lexeme"],s]
            if p:want.update(p["keys"])
        approved=read_approved(a.approved/s,cfg[s],want)
        raw=None
        if s in {COR,LIF,RNC,RW,LEXIQUE,LEXIK,DLEX}:raw=raw_member(a.artifacts,manifest[s])
        if s==COR:
            heads,parents,frows,invalid,info=corpes(raw,want);audits[s]=info
        elif s==LIF:
            native,info=lifcach(raw,want);audits[s]=info
        elif s in {RNC,RW,LEXIQUE,LEXIK,DLEX}:
            native,den,info=native_lemma(s,raw,want);audits[s]=info
        elif s in {LEIP,SLR,RUS,BNC}:
            selected={q["lexeme"]:pmap[q["lexeme"],s] for q in qs if pmap[q["lexeme"],s]}
            hits,den,info=raw_envelopes(s,a,manifest,selected);audits[s]=info
        else:audits[s]={"approved_only":True}
        for q in qs:
            i=q["lexeme"];scope=q["scope"];par=pmap[i,s];keys={key(w) for w in scope["words"]};extended=keys|set(par["keys"] if par else [])
            ar={tuple(r):r for k in extended for r in approved.get(k,[])}
            approved_rows=sorted(ar.values());approved_upper=add_up(sum(D(str(r[2])) for r in approved_rows))
            proof=None;cap=None
            if s==COR:
                ids=sorted(set().union(*(parents.get(k,set()) for k in extended)))
                # Positive source group can bound the recorded head; require
                # all matching parent group form counts to reconcile.
                if ids and not set(ids)&invalid:
                    r=[heads[x] for x in ids];cap=max(up(sum(x[4] for x in r),184108153),approved_upper)
                    proof=dict(kind="complete_CORPES_native_form_parent_envelope",parent_groups=r,matching_form_rows=[r for k in sorted(extended) for r in frows.get(k,[])],denominator=184108153)
                elif not ids and par and scope["bound"] and not scope["source_aliases"] and not approved_rows:
                    cap=0.;proof=dict(kind="complete_CORPES_recorded_paradigm_absence",parent_groups=[],denominator=184108153,source_annotation_zero_only=True)
            elif s==LIF:
                rr=sorted({tuple(r):r for k in extended for r in native.get(k,[])}.values())
                if rr:
                    cap=max(up(sum(r[3] for r in rr),451339902),approved_upper)
                    proof=dict(kind="complete_LIFCACH_native_recorded_lemma_envelope",raw_rows=rr,denominator=451339902)
                # Isolated tagging can merge a wordform into a different
                # lemma. Do not equate absence to a contextual lexical zero.
            elif s in {RNC,RW,LEXIQUE,LEXIK,DLEX}:
                rr=sorted({tuple(r):r for k in extended for r in native.get(k,[])}.values())
                if rr:
                    if s==LEXIQUE:rr=list({(r[1],r[2]):r for r in rr}.values())
                    cap=max(native_value(s,rr,den),approved_upper)
                    proof=dict(kind="positive_native_recorded_head_envelope",raw_rows=rr,denominator=den)
            elif s in {LEIP,SLR,RUS,BNC} and par:
                rr=hits[par["prefix"]];n=sum(r[2] for r in rr)
                # Outward rounding per row bounds the legacy summed rounded
                # values; adding approved observations is conservative.
                native_up=max(up(n,den),add_up(sum(D(str(up(r[2],den))) for r in rr)))
                cap=add_up(D(str(native_up))+D(str(approved_upper))+(D(str(up(100,den)))*len(par["forms"]) if s==SLR else 0))
                proof=dict(kind="source_native_closed_recorded_paradigm_prefix_envelope",raw_rows=rr,denominator=den,count=n,legacy_approved_normalizer=True)
            # The full annotated original inventories support absence only for
            # confirmed head scopes with a complete documented paradigm. No
            # such rule is used for RNC or other document-filtered lists.
            if cap is None and s==LIF and par and scope["bound"] and not scope["source_aliases"] and not approved_rows and not any(native.get(k) for k in extended):
                cap=0.;proof=dict(kind="complete_LIFCACH_recorded_paradigm_absence",raw_rows=[],denominator=451339902,source_annotation_zero_only=True)
            if cap is None and scope["editorial_label"] and approved_rows:
                cap=approved_upper
                proof=dict(kind="archive_display_gloss_lookup_approved_lemma_envelope",raw_rows=[],denominator=None)
            if cap is None:
                stats[s]["held_no_proven_route"]+=1;continue
            if cap<q["prior"][0]:
                stats[s]["held_lower_conflict"]+=1;continue
            proof.update(scope_identity=scope,paradigm=par,lookup_keys=sorted(extended),approved_rows=approved_rows,approved_IPM_upper=approved_upper,
                         sense_IPM_certified=False,unverified_aliases_not_claimed=True,source_native_recorded_scope_only=True)
            item={k:q[k] for k in ("lexeme","source","language","word","prior")}
            item.update(new=[q["prior"][0],cap,None],state=REV,revision=REV,approved_sha256=cfg[s],original_sha256=source_sha,proof=proof)
            patch.append(item);stats[s]["changed"]+=1
            if cap==0:stats[s]["changed_zero_recorded_scope"]+=1
    patch.sort(key=lambda x:(x["lexeme"],x["source"]))
    for s,x in stats.items():
        need(x["prior_unknown"]==sum(v for k,v in x.items() if k=="changed" or k.startswith("held_")),"residual census "+s)
    f=a.out/"bounds.jsonl.gz"
    with f.open("wb") as stream,gzip.GzipFile(fileobj=stream,mode="wb",filename="",mtime=0) as g:
        for x in patch:g.write((J(x)+"\n").encode())
    audit=dict(base_sha256=sha(a.base),source_manifest_sha256=sha(a.manifest),correction_sha256=sha(f),corrections=len(patch),
        sources={s:dict(x) for s,x in sorted(stats.items())},source_audits=audits,morphology=morph_audit,wiktextract=wiki_audit,prior_unknown=len(residual),complete=False)
    ap=a.out/"source-audit.json";ap.write_text(J(audit)+"\n");print(J(audit),flush=True)
    need(patch,"no evidence-bearing correction")
    expected={(x["lexeme"],x["source"]):x for x in patch}
    def auditcheck(x,m,mp):
        need(x==audit and sha(a.leipzig)==LEIP_RAW and sha(a.bnc)==BNC_DOC,"source audit lock")
    def rowcheck(x,r,cfg,m,au,db):
        i,s=x["lexeme"],x["source"]
        need(x==expected[i,s] and r is not None and list(r[:4])==x["prior"] and tuple(r[4:6])==(x["language"],x["word"]) and cfg[s]["sha256"]==x["approved_sha256"],"exact row identity")
        need(proper_scope(db,i,x["language"],x["word"])==x["proof"]["scope_identity"],"scope proof drift")
        need(not json.loads(r[-1]).get("conflicts") and not x["proof"]["sense_IPM_certified"] and x["new"][0]==x["prior"][0] and x["new"][2] is None,"interval scope")
    rr=apply(a.base,f,ap,a.manifest,a.out/"corrected.sqlite",a.out/"integration-receipt.json",policy=dict(base=sha(a.base),ledger=LEDGER,revision=REV,audit=auditcheck,row=rowcheck))
    need(rr["unknown_upper"]==len(residual)-len(patch) and all(v["prior_strict_not_reproduced"]==0 and v["documented_winner_changed_or_lost"]==0 for v in rr["rank_status"].values()),"narrowing regression")
    with ro(a.out/"corrected.sqlite") as db:
        remaining=[dict(source=s,language=l,unknown=n) for s,l,n in db.execute("SELECT source_id,language,count(*) FROM ipm_lexeme_source WHERE ipm_upper IS NULL GROUP BY source_id,language ORDER BY source_id")]
    (a.out/"remaining.json").write_text(J(remaining)+"\n")
    print("RESIDUAL",J(remaining),flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("base","parent","manifest","approved","artifacts","leipzig","bnc","morph","morph-lock","out"):
        p.add_argument("--"+k,type=Path,required=True)
    build(p.parse_args())
