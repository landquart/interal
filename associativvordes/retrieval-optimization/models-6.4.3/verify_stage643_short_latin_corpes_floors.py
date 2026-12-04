"""Rebind documented Spanish lexical heads to the checksum-pinned CORPES POS replay."""
from argparse import ArgumentParser
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
import gzip,json,math,sqlite3
from inventory_model_frequency_scopes import digest
from integrate_stage643_development_ledger import cap_from_base
from recover_corpes_original_lemma_pos import SID,PIN,URL,read_loci

BASE="dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1"
ES="b25cd18584e510c516e4c9afac42a87e5acfd6bc1a13ea96a94057899521a427"
RECEIPT="67b3369269298c00f3e039c98f2113e61745b619a906412b116a85f8a56e52bc"
PACKETS={"stage643-short-latin-reviewed-models.json":"cea048d546535de31fc656d29d182445ef7405b4aa70837a3bffaa2946d5e201",
         "stage643-short-latin-reviewed-models-02.json":"5667f97aba7d2d57ebab947c386b7bc803336b98f07eff9ee41168838c5b428b"}
ALLOW={"12647":"adj","4448":"adj","5307":"adj","5769":"noun"}
def run(base,native,out,corpes_raw=None):
    w=Path(__file__).parent
    receipt=w/"corpes-original-lemma-pos-receipt.json"
    if (digest(base),digest(native),digest(receipt))!=(BASE,ES,RECEIPT):raise ValueError("archive, lexical edition or CORPES receipt drift")
    lock=json.loads(receipt.read_text())
    raw=gzip.decompress((w/"corpes-original-lemma-pos-scopes.jsonl.gz").read_bytes())
    if sha256(raw).hexdigest()!=lock["pos_scope_sha256"] or lock["original_sha256"]!=PIN:raise ValueError("lexeme/POS corpus lane drift")
    lanes={a["archive_id"]:a for a in map(json.loads,raw.splitlines()) if a["archive_id"] in ALLOW}
    if corpes_raw:
        if digest(corpes_raw)!=PIN:raise ValueError("original CORPES edition changed")
        original,_=read_loci(corpes_raw)
    forms={}
    for n,h in PACKETS.items():
        path=w/n
        if digest(path)!=h:raise ValueError("reviewed model packet changed")
        for r in json.loads(path.read_text())["records"]:
            i=r["scope"].split(":")[-1]
            if i in ALLOW:forms[i]=r
    pending={q["word"] for q in forms.values()}
    by_word={word:[] for word in pending}
    import re
    names=re.compile(rb'"word"\s*:\s*"(?:'+b'|'.join(t.encode() for t in sorted(pending))+b')"',re.I)
    with gzip.open(native,"rb") as f:
        for i,b in enumerate(f,1):
            if not names.search(b):continue
            a=json.loads(b);n=a.get("word","").casefold()
            if n not in pending or a.get("lang_code")!="es":continue
            slots=[(j,s["glosses"]) for j,s in enumerate(a["senses"]) if s.get("glosses") and not s.get("form_of") and not s.get("alt_of")]
            if slots:by_word[n].append((i,sha256(b).hexdigest(),a["word"],a["pos"],slots))
    if i!=814137:raise ValueError("native dictionary census incomplete")
    outrows=[]
    with sqlite3.connect(base.resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as db:
        for i,pos in sorted(ALLOW.items()):
            r=forms[i];word=r["word"];id=r["scope"]; t=lanes[i]
            a=db.execute("select family,lexeme_id,sense_id,payload from archival_diagnostic where id=? and split='development' and status='derivative_working_only' and language='es' and word=?",(id,word)).fetchone()
            if not a or a[:3]!=(r["family"],r["lexeme"],r["sense"]) or json.loads(a[3])["gloss"]!=r["gloss"]:
                raise ValueError("exact archived identity changed")
            head,=[h for h in by_word[word] if h[3]==pos or h[3]=="name"]
            if head[2:4]!=(word,pos) or not any(r["gloss"] in glosses for _,glosses in head[4]):raise ValueError("word/POS lexical head not uniquely attested")
            code={"noun":"N","adj":"A"}[pos]
            if ((t["family"],t["word"],t["lexeme_id"],t["sense_id"],t["grammatical_code"],t["source_status"],t["approved_source_id"])
                !=(r["family"],word,r["lexeme"],r["sense"],code,"reconciled_labeled_lemma_POS",SID) or t["sense_frequency_asserted"]):
                raise ValueError("the persisted original corpus POS proof does not match that exact archive scope")
            a=db.execute("select payload from spelling_frequency where language='es' and word=? and mode='exact'",(word,)).fetchone()
            data=json.loads(a[0]); n=data["categories"]["normative"]; corpus,=[x for x in data["observations"] if x["source"]==SID];obs,=corpus["hits"]
            if obs["spelling"]!=word or obs["match"]!="exact" or n["sourceIds"]!=[SID] or not math.isclose(n["weight"],3/7,rel_tol=1e-12):
                raise ValueError("spelling ceiling or normative source drift")
            ipm=Decimal(t["positive_lemma_POS_ipm"])
            if not 0<ipm<=Decimal(str(obs["ipm"])) or ipm!=sum(Decimal(p[3]) for p in t["exact_POS_loci"]):
                raise ValueError("the labeled original rows do not reconcile to the spelling lane")
            if corpes_raw and [[a,b,c,str(d),e] for a,b,c,d,e in original[word] if b==code]!=t["exact_POS_loci"]:
                raise ValueError("raw CORPES POS reconciliation drift")
            F=[n["weight"]*min(100,100*math.log1p(float(ipm))/math.log(301)),cap_from_base(data)]
            if not 0<F[0]<=F[1]<=100:raise ValueError("bad interval")
            outrows.append(dict(scope=id,family=r["family"],language="es",word=word,lexeme=r["lexeme"],sense=r["sense"],
                model=r["documented_model"],first_component=r["documented_first_component"],F=F,typed_corpus_ipm=str(ipm),
                source=SID,lexical_head=dict(edition_sha256=ES,line=head[0],raw_sha256=head[1],pos=head[3]),
                original_loci=t["exact_POS_loci"],frequency_is_lemma_not_specific_sense=True,working_only=True))
    packet=dict(model_packet_pins=PACKETS,frequency_receipt_pin=RECEIPT,source_url=URL,original_sha256=PIN,raw_original_replayed=corpes_raw is not None,
        rows=outrows,production_changed=False,global_representative_certified=False,applied_to_experimental_registry=False,
        held={"confluencia":"Same-normalized proper-name head requires raw agreement on casing; not allocated.",
              "adjudication":"Lexique shows NOM 0.20 IPM; two separate ordinary readings in the native source, no shared aggregate assigned."})
    out.write_text(json.dumps(packet,sort_keys=True,ensure_ascii=False,indent=2)+"\n")
    print([(a["word"],a["F"]) for a in outrows])
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("base","native","out"):p.add_argument("--"+n,type=Path,required=True)
    p.add_argument("--corpes-raw",type=Path)
    run(**vars(p.parse_args()))
