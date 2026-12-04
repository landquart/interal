"""Rebind exact single-head Spanish frequency strata from previously checked CORPES loci."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
import gzip,json,math,re,sqlite3
from inventory_model_frequency_scopes import digest
from integrate_stage643_development_ledger import cap_from_base
from recover_corpes_original_lemma_pos import SID,PIN,URL,read_loci

BASE="dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1"
BLOCK="8ce0074a02948b4d34e2357cf64b2f14803a1394ca19b400bf4ea9adfa75381f"
ES="b25cd18584e510c516e4c9afac42a87e5acfd6bc1a13ea96a94057899521a427"
NATIVE="206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1"
RECEIPT="67b3369269298c00f3e039c98f2113e61745b619a906412b116a85f8a56e52bc"
PACKETS={'stage643-esit-wave07-editorial-models.json': '08d64cdd3fd901f2fb72f093a3ce351870bcb9621392077a94d6835d1279b890', 'stage643-esit-wave08-editorial-models.json': 'ccc6f5a2126c01b933818b47e4cdf22e8e7b74a594d7e86cee42cc27c8b73b5c'}
CASES={'3565': ('dentista', 'noun', 87213, 'f87e14efd70acf470e29020d7754bf9bdf99bf72f9aac52e1cc8d1575e32285e', 1988, '26711b56fd120c9b2d730222204e8d165b3eabef389fd45d67753b1df93c2198', 'https://dle.rae.es/dentista'), '1754': ('altercado', 'noun', 263563, 'd17624a080b9b341e2cd72e9b6ed88c6cbe6373fec3bca1749183815cee5c3a6', 58741, 'ed25a9e7357cb04a21d9cbc38035dfb5f4ca02b19a0219f1768366011bd19391', 'https://dle.rae.es/altercado'), '12726': ('vocacional', 'adj', 238947, '67d6b2547e065a237b6404af30be523c451f75132782109779d4199b824e1069', None, None, 'https://dle.rae.es/vocacional'), '3997': ('coexistir', 'verb', 18541, '11be965379b7e237495c075d478af1503cfb27cf225c0913fc08561c5a141c7f', 481860, 'b2017c6fd0ebac5b1bb90a521a00e84c92a6f3001fbb856f57f2af73807b7561', 'https://dle.rae.es/coexistir'), '4000': ('coexistencia', 'noun', 366857, '8daa834c518d00221553c18ec536c0ff8f5f7e5e64074d2e20b7a38b3a2cc2d4', 481864, '82d8ee1ef0d7af6e0be40c7caea8e7cec8e476017c96957a33a47dc1bdf66ace', 'https://dle.rae.es/coexistencia')}
EDITORIAL={'dentista': 'DLE one noun for specialist in dentistry, matching independent Spanish native specialization.', 'altercado': 'DLE one noun for a dispute or argument, matching both frozen dictionaries.', 'vocacional': 'DLE one adjective meaning of or relating to vocation; absent in frozen recipient-language edition.', 'coexistir': 'DLE one verb to exist at the same time as another; matching frozen editions.', 'coexistencia': 'DLE one noun for simultaneous existence; matching frozen editions.'}
WORDS={a[0]:a[1] for a in CASES.values()}
REA=re.compile(rb'"word"\s*:\s*"(?:'+b'|'.join(t.encode() for t in sorted(WORDS))+rb')"',re.I)

def scan(path,pin,nc):
    if digest(path)!=pin:raise ValueError("dictionary edition drift")
    out={x:[] for x in WORDS}
    with gzip.open(path,"rb") as f:
        for i,b in enumerate(f,1):
            if not REA.search(b):continue
            n=json.loads(b);kw=n.get("word","").casefold()
            if kw not in WORDS or n.get("lang_code")!="es" or n.get("pos") not in {WORDS[kw],"name"}:continue
            slots=[(j,s["glosses"]) for j,s in enumerate(n["senses"]) if s.get("glosses") and not s.get("form_of") and not s.get("alt_of")]
            if slots:out[kw].append(dict(line=i,spelling=n["word"],pos=n["pos"],slots=slots,raw_sha256=sha256(b).hexdigest(),
                                         edition_sha256=pin))
    if i!=nc:raise ValueError("dictionary census mismatch")
    return out

def run(work,base,supplement,native,blockers,out,corpes_raw=None):
    receipt=work/"corpes-original-lemma-pos-receipt.json"
    if (digest(base),digest(receipt))!=(BASE,RECEIPT):raise ValueError("archive or CORPES receipt drift")
    b=gzip.decompress(blockers.read_bytes())
    if sha256(b).hexdigest()!=BLOCK:raise ValueError("wrong frozen blocker snapshot")
    eligible={s:r["model_keys"] for r in map(json.loads,b.splitlines())
               if r["language"]=="es" and r["first_actual_blocker"]=="original_lexeme_frequency_unresolved"
               for s in r["scopes_awaiting_typed_frequency_proof"]}
    lock=json.loads(receipt.read_text())
    raw=gzip.decompress((work/"corpes-original-lemma-pos-scopes.jsonl.gz").read_bytes())
    if sha256(raw).hexdigest()!=lock["pos_scope_sha256"] or lock["original_sha256"]!=PIN:raise ValueError("lexeme/POS corpus lane drift")
    lanes={a["archive_id"]:a for a in map(json.loads,raw.splitlines()) if a["archive_id"] in CASES}
    if corpes_raw:
        if digest(corpes_raw)!=PIN:raise ValueError("original CORPES edition changed")
        original,_=read_loci(corpes_raw)
    forms={}
    for n,h in PACKETS.items():
        path=work/n
        if digest(path)!=h:raise ValueError("reviewed model packet changed")
        forms.update({r["scope"].rsplit(":",1)[1]:r for r in json.loads(path.read_text())["records"] if r["scope"].rsplit(":",1)[1] in CASES})
    with ThreadPoolExecutor(2) as pool:
        a=pool.submit(scan,supplement,ES,814137);c=pool.submit(scan,native,NATIVE,1019825);su,na=a.result(),c.result()
    rows=[]
    with sqlite3.connect(base.resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as db:
        for i,(word,pos,sl,sh,nl,nh,editorial) in CASES.items():
            r=forms[i];sid=r["scope"];t=lanes[i];m=r["documented_model"]
            if eligible.get(sid)!=[m]:raise ValueError("scope not pending this documented head")
            a=db.execute("select family,lexeme_id,sense_id,payload from archival_diagnostic where id=? and split='development' and status='derivative_working_only' and language='es' and word=?",(sid,word)).fetchone()
            if not a or a[:3]!=(r["family"],r["lexeme"],r["sense"]) or json.loads(a[3])["gloss"]!=r["gloss"]:
                raise ValueError("exact archived identity changed")
            s,=su[word]
            if ((s["spelling"],s["pos"],s["line"],s["raw_sha256"])!=(word,pos,sl,sh)
                or s["slots"] != [(0,[r["gloss"]])]):
                raise ValueError("not a literal single-head lexical match")
            n=None
            if nl is not None:
                n,=na[word]
                if (n["spelling"],n["pos"],n["line"],n["raw_sha256"],len(n["slots"]))!=(word,pos,nl,nh,1):
                    raise ValueError("independent native reading drift")
            elif na[word]:
                raise ValueError("unreviewed native sense in local view")
            model_source=r["source"]
            if s["line"]!=model_source["line"] or s["raw_sha256"]!=model_source["raw_sha256"] or s["slots"][0][0]!=model_source["slot"]:
                raise ValueError("reviewed earliest formation was not linked to exact corpus head")
            code={"noun":"N","adj":"A","verb":"V"}[pos]
            if ((t["family"],t["word"],t["lexeme_id"],t["sense_id"],t["grammatical_code"],t["source_status"],t["approved_source_id"])
                !=(r["family"],word,r["lexeme"],r["sense"],code,"reconciled_labeled_lemma_POS",SID) or t["sense_frequency_asserted"]):
                raise ValueError("original corpus proof drifts from archived lexical head")
            p,=db.execute("select payload from spelling_frequency where language='es' and word=? and mode='exact'",(word,)).fetchone()
            p=json.loads(p); norm=p["categories"]["normative"];corpus,=[x for x in p["observations"] if x["source"]==SID];obs,=corpus["hits"]
            if obs["spelling"]!=word or obs["match"]!="exact" or norm["sourceIds"]!=[SID] or not math.isclose(norm["weight"],3/7,rel_tol=1e-12):
                raise ValueError("spelling ceiling or normative source drift")
            ipm=Decimal(t["positive_lemma_POS_ipm"])
            if not 0<ipm<=Decimal(str(obs["ipm"])) or ipm!=sum(Decimal(p[3]) for p in t["exact_POS_loci"]):
                raise ValueError("original POS rows do not reconcile to spelling lane")
            if corpes_raw and [[a,b,c,str(d),e] for a,b,c,d,e in original[word] if b==code]!=t["exact_POS_loci"]:
                raise ValueError("raw CORPES reconciliation drift")
            F=[norm["weight"]*min(100,100*math.log1p(float(ipm))/math.log(301)),cap_from_base(p)]
            if not 0<F[0]<=F[1]<=100:raise ValueError("invalid frequency interval")
            rows.append(dict(scope=sid,family=r["family"],language="es",word=word,lexeme=r["lexeme"],sense=r["sense"],
                  model=m,first_component=r["documented_first_component"],F=F,typed_corpus_ipm=str(ipm),
                  source=SID,lexical_head={k:s[k] for k in ("edition_sha256","line","raw_sha256","pos")},
                  primary_editorial_head=editorial,editorial_reading_review=EDITORIAL[word],native_lexical_head={k:n[k] for k in ("edition_sha256","line","raw_sha256","pos")} if n else None,
                  original_loci=t["exact_POS_loci"],frequency_is_lemma_not_specific_sense=True,working_only=True))
    packet=dict(model_packet_pins=PACKETS,frequency_receipt_pin=RECEIPT,source_url=URL,original_sha256=PIN,raw_original_replayed=corpes_raw is not None,
        rows=rows,production_changed=False,global_representative_certified=False,applied_to_experimental_registry=False)
    out.write_text(json.dumps(packet,sort_keys=True,ensure_ascii=False,indent=2)+"\n")
    print([(a["word"],a["F"]) for a in rows])

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","base","supplement","native","blockers","out"):
        p.add_argument("--"+n,type=Path,required=True)
    p.add_argument("--corpes-raw",type=Path)
    run(**vars(p.parse_args()))
