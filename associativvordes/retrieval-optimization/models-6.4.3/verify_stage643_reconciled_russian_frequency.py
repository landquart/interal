"""Reconcile four development Russian nouns to pinned RNC/ruWaC lemma-POS counts."""
import argparse, gzip, hashlib, json, re, sqlite3
from pathlib import Path
from decimal import Decimal
from collections import defaultdict
from load_stage643_reconciled_development import OVERLAY_PIN
from recover_sharoff_ru_pos_strata import SOURCES,rounded_ipm
from review_frequency_model_frontier import recalc

BASE="dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1"
RU="86a781a5685d614efd439e326eed0bf0ad9cda9f67b854f8b6c93212c5345b3e"
CFG="d1a0777c5318b35992b60413cf43de203e3f1b7b709b1f3d5e7c5ca769cdee79"
RECEIPT="2918efe7f7bab44b4625af88f148c264589afe40d97668bcd0c48c432e8ff123"
TARGET={"3582":"дантист","4270":"финиш","5434":"омофон","10584":"сиквел"}

def sha(b): return hashlib.sha256(b).hexdigest()
def pinned(path,want):
    with path.open("rb") as f:
        if hashlib.file_digest(f,"sha256").hexdigest()!=want: raise ValueError(f"{path.name} changed")

def run(base,native,cfgpath,approved,out):
    w=Path(__file__).resolve().parent
    for p,d in [(base,BASE),(native,RU),(cfgpath,CFG),(w/"sharoff-ru-pos-receipt.json",RECEIPT),
                (w/"eight-stream-8-reconciled-overlay.json",OVERLAY_PIN)]:
        pinned(p,d)
    settings={x["id"]:x for x in json.loads(cfgpath.read_text())["sources"]}
    src={"ru/"+x["approved"]:x for x in SOURCES.values()}
    receipt=json.loads((w/"sharoff-ru-pos-receipt.json").read_text())
    for name,x in SOURCES.items():
        n="ru/"+x["approved"]
        verified=receipt["sources"][name]
        pinned(approved/n,settings[n]["sha256"])
        if verified["approved_sha256"]!=settings[n]["sha256"] or verified["original_sha256"]!=x["sha256"]:
            raise ValueError("unapproved frequency edition")
    q=gzip.decompress((w/"sharoff-ru-pos-scope-observations.jsonl.gz").read_bytes())
    if sha(q)!=receipt["sha256_decompressed_jsonl"]:
        raise ValueError("tagged counts changed")
    by={(r["archive_id"],r["approved_source_id"]):r for r in map(json.loads,q.splitlines()) if r["archive_id"] in TARGET}
    packets={r["scope"]:r for r in json.loads((w/"eight-stream-8-reconciled-overlay.json").read_text())["patched_model_rows"]}
    pat=re.compile(rb'"word"\s*:\s*"(?:'+b'|'.join(t.encode() for t in TARGET.values())+b')"')
    heads=defaultdict(list)
    with gzip.open(native,"rb") as f:
        for i,b in enumerate(f,1):
            if not pat.search(b): continue
            r=json.loads(b);n=r.get("word")
            if n not in TARGET.values() or r.get("lang_code")!="ru" or r.get("pos")!="noun": continue
            slots=[(j,s["glosses"]) for j,s in enumerate(r["senses"]) if s.get("glosses") and not s.get("form_of") and not s.get("alt_of")]
            if slots: heads[n].append((i,sha(b),slots))
    if i!=443260:raise ValueError("native dictionary incomplete")
    output=[]
    with sqlite3.connect(base.resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as db:
        for id,word in sorted(TARGET.items(),key=lambda x:int(x[0])):
            scope="et11:membership:"+id; p=packets[scope]
            family,lex,sense,pay=db.execute("select family,lexeme_id,sense_id,payload from archival_diagnostic where id=? and split='development' and status='derivative_working_only' and language='ru' and word=?",(scope,word)).fetchone()
            archive=json.loads(pay)
            ((line,h,[(slot,gloss)]),)=heads[word]
            if archive["gloss"] not in gloss or archive["source_status"]!="confirmed":raise ValueError("archived reading changed")
            sp=json.loads(db.execute("select payload from spelling_frequency where language='ru' and word=? and mode='exact'",(word,)).fetchone()[0])
            obs=[]; proofs=[]
            for x in sp["observations"]:
                n=x["source"]; lo=0;hi=None if any(r["match"]!="exact" for r in x["hits"]) else x["upper_IPM"]
                proof=by.get((id,n))
                if proof and proof["source_status"]=="all_reconciled_frequency_at_requested_tag":
                    if (proof["word"],proof["lexeme_id"],proof["sense_id"],proof["grammatical_scope"])!=(word,lex,sense,"noun"): raise ValueError("original POS identity drift")
                    value=rounded_ipm(proof["measured_tag_count"],src[n]["denominator"])
                    if value!=Decimal(proof["approved_exact_ipm"]) or [Decimal(str(r["ipm"])) for r in x["hits"] if r["match"]=="exact" and r["spelling"]==word]!=[value]:
                        raise ValueError("original count did not reproduce locked source")
                    lo=float(value); hi=lo if hi is not None else hi
                    proofs.append(dict(source=n,source_POS_rows=proof["source_pos_rows"],exact_IPM=str(value)))
                obs.append(dict(source=n,ipm=[lo,hi]))
            F,_=recalc(obs,settings)
            if not 0<F[0]<=F[1]:raise ValueError("invalid frequency bounds")
            output.append(dict(scope=scope,word=word,language="ru",family=family,lexeme=lex,sense=sense,model=p["model"],first_component=p["first_component"],F=F,typed_corpus_counts=proofs,native_locus=[RU,line,h,slot],frequency_is_lemma_not_specific_sense=True,working_only=True))
    data=dict(input_overlay_sha256=OVERLAY_PIN,frequency_lock_sha256=CFG,russian_lexical_intervals=len(output),
        records=output,frequency_working_registry_changed=False,global_representative_certified=False,production_changed=False,
        not_bound={"аудиторский":"RNC merges adjectives and adverbs; native dictionary gives two readings. Do not assign both to the archive scope."})
    out.write_text(json.dumps(data,sort_keys=True,ensure_ascii=False,indent=2)+"\n")
    print([(a["word"],a["F"]) for a in output])

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("base","native","cfgpath","approved","out"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    run(**vars(a))
