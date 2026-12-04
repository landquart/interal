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
BLOCK="344a416c62f23ac7cd0ba3c724ecbf5740ba5eabe7ead3710df66fd68ce8d3d2"
ES="b25cd18584e510c516e4c9afac42a87e5acfd6bc1a13ea96a94057899521a427"
NATIVE="206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1"
RECEIPT="67b3369269298c00f3e039c98f2113e61745b619a906412b116a85f8a56e52bc"
PACKETS={'stage643-prompt4-es-it-models.json': '2bb73c126bbd4b5dbb938aced53c339d5a0a72cc8e2d94b8e3de958b9a4fe665', 'stage643-esit-wave06-editorial-models.json': '9414999c0cf0fa1814e08e5cf4581191575910ee6e3190c9b5774ad73b3c49c2', 'stage643-esit-wave06-followup-models.json': 'e5b401ec194a0ada65d52fe0c751bd70cc900bd3856d3d68e5cc5b43ab54a0c0'}
CASES={'4452': ('uniforme', 'noun', 115243, '20c07093b45bd7ba76f14ae102f0da934d8d8fc451545af586ff1116039c2ebe', 523, '97ed6c9e5fb434f1f84d7eef09d466200dce8b32c72736d165e6b298588d0173', 'https://dle.rae.es/uniforme'), '5274': ('habituar', 'verb', 239910, '556b7c70f17a9028851fc4b08f0dd3f3b9eb7d3efa441d7197958dbbb8315e70', 862131, '2fe594338fe06b6076461f4f086b76adf3c0647e3448eb6b943694233b50af38', 'https://dle.rae.es/habituar'), '2882': ('cognitivo', 'adj', 132061, '77a6994958968e44c3207844014ef4f18cd62ca5a991979dbf9aaec9e327debf', 13096, '4e087c041f3f49af6e653d8bb1d7ef665dd21fad0b094f5d8c33152f97c45dd0', 'https://dle.rae.es/cognitivo'), '4523': ('refracción', 'noun', 256180, '0f42ed75144a84a9d23693449f7c0343d6de34ec0610361c802fd54090318348', 15212, 'dd8b16f7bba0c49e4b67bbb070ebc0002ee068803363cd6a6c84890be392232f', 'https://dle.rae.es/refracci%C3%B3n')}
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
            s,=su[word];n,=na[word]
            if ((s["spelling"],n["spelling"],s["pos"],n["pos"],s["line"],s["raw_sha256"],n["line"],n["raw_sha256"])
                    !=(word,word,pos,pos,sl,sh,nl,nh) or len(s["slots"])!=1 or len(n["slots"])!=1
                    or r["gloss"] not in s["slots"][0][1]):
                raise ValueError("not a literal single-head lexical match")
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
                  primary_editorial_head=editorial,native_lexical_head={k:n[k] for k in ("edition_sha256","line","raw_sha256","pos")},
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
