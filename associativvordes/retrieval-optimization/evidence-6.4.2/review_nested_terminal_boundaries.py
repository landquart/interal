"""Audit the exact present-day terminal of strongly labeled historical article routes."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
from intake_stage642 import dump

VERIFIED={
 ("fr","tisser","verb"):("tex","tiss-","TLFi establishes texere → tistre/tissir → tisser; tiss- is also the documented modern carrier of the already certified tissu branch.","https://www.cnrtl.fr/definition/tisser"),
 ("es","pedicoj","noun"):("ped","ped-","DLE gives Latin pes/pedis plus cojo for the single one-footed hop reading.","https://dle.rae.es/pedicoj"),
 ("es","judicar","verb"):("judic","judic-","The raw article explicitly gives the learned Latin iudicare link and the same judging reading, retaining judic-. ",None),
 ("en","cedural","adj"):("ced","ced-","The source identifies the explicit ceding reading retaining ced- and Latin cedere; no transfer to procedural or unrelated ced spellings.",None),
 ("es","salpresar","verb"):("sal","sal-","The exact article defines preservation/seasoning with salt and a directed sal link. The independent constituent sal survives.",None),
 ("en","attingent","adj"):("tag","tting-","The learned Latin form attingens retains the atting- branch of tangere; the article's exact touching reading identifies that boundary.",None),
 ("de","Versionsnummer","noun"):("numer","nummer-","The exact compound identifies the version's number; the German Nummer base and its Latin numerus loan chain are cited separately.",None),
}
CORP={
 "Fremdkörper":"an object treated as a foreign body in the exact documented reading",
 "Gelbkörper":"corpus luteum, the specific anatomical body",
 "Glaskörper":"the vitreous body",
 "Körperhälfte":"one half of the body",
 "Körperlänge":"body length",
 "Körpermaß":"a measurement of the body",
 "Körperverfassung":"the constitution or physical condition of the body",
 "Oberkörper":"the upper body",
 "Schwellkörper":"the corpus cavernosum",
 "Vorderkörper":"the forebody",
 "Wirbelkörper":"the body of a vertebra",
 "körpereigen":"originating in the organism's own body",
 "Körperschaftssteuer":"the tax on the exact archived corporate-body noun Körperschaft",
}
SPECIAL={
 "agé":"The spelling resembles agere but the source must independently identify the modern verb as a lexical head rather than a loose transcription or French homograph.",
 "oyez":"The heralding cry, the verbal use and the noun are three separate readings; a shared older French hear lineage does not independently establish a current aud- carrier.",
 "spinifex":"The geological adjective comes through the taxon/name Spinifex. The article also lists its Latin components; that is not a direct English facere borrowing or an adjudicated modern carrier.",
 "hazaña":"The raw article gives competing Arabic evidence along with the Latin facio hypothesis. The path parser must not select the Latin link alone as the established origin.",
 "secuoya":"The botanical naming is debated between Latin sequor and commemoration of Sequoyah.",
 "sequoia":"The botanical naming is debated between Latin sequor and commemoration of Sequoyah.",
 "секвойя":"The botanical naming is debated between Latin sequor and commemoration of Sequoyah.",
 "reja":"Current methodology rejects the agricultural reja as a regul- carrier. Match the native authority by exact agricultural meaning, not the grille homonym.",
 "rail":"The spelling is not accepted from an etymological tree alone: English/French rail and their relation to regula need the current correspondence boundary separately.",
 "raíl":"The noun is a loan of rail; a modern Spanish candidate does not inherit membership from the reported Latin ancestry.",
 "morfound":"The modern archaic English form needs exact boundary independent of the long source route and with the two POS domains separate.",
 "font":"The exact overlay-text verb is from the typography reading; a common etymological link is not a current documented fund- carrier.",
}
def contains_component(raw,base):
    for i,t in enumerate(raw["etymology_templates"]):
        a=t.get("args",{})
        if a.get("1")!="de":continue
        if t["name"] in {"af","affix","compound","com+","compound+"}:
            operands=[v for k,v in a.items() if k.isdigit() and int(k)>=2]
        elif t["name"]=="ety" and a.get("2")==":af":
            operands=[v for k,v in a.items() if k.isdigit() and int(k)>=3]
        else:continue
        if base in operands:return i
    return None

def run(work):
    raw=gzip.decompress((work/"nested-source-routes-replay.jsonl.gz").read_bytes())
    pin=json.loads((work/"nested-article-route-receipt.json").read_text())
    if sha256(raw).hexdigest()!=pin["replayed_routes_sha256"]:raise ValueError("input routes changed")
    context=gzip.decompress((work/"nested-source-exact-raw-cache.json.gz").read_bytes())
    if sha256(context).hexdigest()!=pin["verified_article_context_sha256"]:raise ValueError("raw article context changed")
    cache=json.loads(context)
    bycase=defaultdict(list)
    for r in map(json.loads,raw.splitlines()):
        if r["route_status"].startswith("directional_history"):
            bycase[r["query"],r["language"],r["word"],r["source_line"]].append(r)
    out=[]
    with sqlite3.connect((work/"experimental-evidence.sqlite").resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as d:
        for (q,l,w,line),rr in bycase.items():
            r=rr[0]; article=cache["reopened"][l][str(line)]
            if article["word"]!=w or cache["requests"][l][str(line)]!=r["source_raw_sha256"]:raise ValueError("exact raw article missing")
            pos=article["pos"]; loc,=r["slot_choices"]
            supplied=VERIFIED.get((l,w,pos)); extra=None; ts=None
            if supplied:
                family,carrier,reason,extra=supplied
                if not q.endswith(":"+family):raise ValueError("foreign family transfer")
                status="confirmed_documentary_current_correspondence"
            elif l=="de" and w in CORP and q=="et11:element:corp":
                base="Körperschaft" if w=="Körperschaftssteuer" else "Körper"
                ts=contains_component(article,base)
                archive=d.execute("""SELECT x.lexeme,x.sense FROM development_archive_crosswalk x JOIN archive_evidence a ON a.id=x.archive_id
                                     WHERE x.family='et11:family:corp' AND x.language='de' AND x.word=?
                                     AND x.linkage='exact_archival_scope' AND a.archive_status='confirmed'""",(base,)).fetchall()
                if ts is not None and len(archive)==1:
                    carrier=base
                    reason="Current article segments "+base+" and defines "+CORP[w]+". Corpus is the historical ancestor of that component, not a direct loan of the whole compound."
                    status="confirmed_documentary_current_correspondence"
                else:status,carrier,reason="insufficient_evidence",None,"No independent explicit component and exact archived reading intersect."
            else:
                status,carrier,reason="insufficient_evidence",None,SPECIAL.get(w,"A correctly reproduced history and a single reading do not independently establish the present equivalent and its exact morphological boundary.")
                if w in {"secuoya","sequoia","секвойя"}:
                    extra="https://www.nhm.ac.uk/discover/giant-sequoia-sequoiadendron-giganteum-worlds-biggest-tree.html"
                if w=="reja":status="documented_deformation_exact_agricultural_reading"
            out.append({"query":q,"family":q.replace(":element:",":family:",1),"language":l,"word":w,
              "source_reading":{"archive_sha256":r["source_archive_sha256"],"raw_sha256":r["source_raw_sha256"],"line":line,"slot":loc,"pos":pos,
                  "current_component_template_slot":ts},
              "route_witness_sha256":[x["witness_sha256"] for x in rr],"carrier":carrier,"reason":reason,
              "independent_reference":extra,"evidence_status":status,"published_membership_changed":False})
    if sum(len(x["route_witness_sha256"]) for x in out)!=103:raise ValueError("route scope omitted")
    rec={"records":len(out),"source_routes":103,"statuses":dict(Counter(x["evidence_status"] for x in out)),
        "sha256":dump(work/"nested-terminal-boundary-results.jsonl.gz",out),"production_changed":False}
    (work/"nested-terminal-boundary-receipt.json").write_text(json.dumps(rec,indent=2,sort_keys=True)+"\n")
    print(rec)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__);p.add_argument("--work",type=Path,required=True)
    run(p.parse_args().work)
