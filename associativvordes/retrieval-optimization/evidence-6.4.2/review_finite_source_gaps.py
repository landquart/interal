"""Close the source-locator gap as exact documentary results, not authority."""
from argparse import ArgumentParser
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path
from intake_stage642 import dump

POSITIVE={
("dic","es","verídico"):(309130,(0,),"dic-","DLE separates verum and -dicus from dicere; the modern truthful adjective retains both visible lexical components.","https://dle.rae.es/ver%C3%ADdico"),
("don","es","donar"):(5853,(0,),"don-","The exact donating verb is independently attested by DLE with immediate Latin donare and unchanged don-.","https://dle.rae.es/donar"),
("don","es","donación"):(135105,(0,),"don-","DLE gives Latin donatio and the exact act of donating; the normative carrier don- remains.","https://dle.rae.es/donaci%C3%B3n"),
("don","it","donare"):(150461,(0,1,2),"don-","Treccani confirms Latin donare from donum. The three exact gift/donation glosses belong to this current donor term.","https://www.treccani.it/vocabolario/donare/"),
("pan","it","panare"):(203239,(0,),"pan-","Treccani gives pane as the verb's base and explicitly defines its coating-with-breadcrumbs reading.","https://www.treccani.it/vocabolario/panare/"),
("pan","it","panforte"):(10218,(0,),"pan-","Treccani independently analyzes the named confection as pane plus forte; pan- remains identifiable despite the specialised target sense.","https://www.treccani.it/vocabolario/panforte/"),
}
SPECIAL={
"Alma":"The sole exact article is a given name, not the distinct lexical noun alma.",
"Kreator":"The Latin creator/creare report does not by itself establish the current correspondence for the separate cresc root.",
"pregiudizievole":"The independently documented visible component is giudizio; this does not establish a current standalone dic- carrier at the same spelling.",
"pregiudizio":"A distinct documented judic/giudiz branch and its two noun readings do not independently carry the prescribed dic-.",
"eterogeneità":"The visible carrier is the Greek -gen- branch; the study lacks an independent current nasc- form.",
"audiología":"The visible -logía belongs to the Greek λόγος branch; the proposed exact Latin leg- correspondence has not been established.",
"homólogo":"The Greek -logo- branch and separate noun/adjective senses must not inherit a Latin leg- decision.",
"Mercantilismo":"The pinned independent edition did not attest this capitalized exact heading; do not transfer from lowercase mercantilismo.",
"Vacationland":"The two exact readings are different place nicknames; their ordinary vacation component cannot grant onomastic scope automatically.",
"misurabile":"The two separate definitions, measurable and definable, do not independently identify an approved exact base and the current boundary of this family.",
"misurazione":"The measurement and surveying slots remain separate; an exact national boundary for ment- is not verified by the archive line alone.",
"counterfeit":"Noun, adjective and verb differ; the modern -feit carrier and the exact national correspondence require independent adjudication.",
"manacle":"A hand restraint, figurative restriction and verb have distinct readings. The historic hand origin alone does not set scope or prove current man- recognition.",
"eretto":"The separate inflection and adjective must not transfer from the broader reger query without a current documented erett- carrier.",
}
def run(work):
    raw=gzip.decompress((work/"reopened-finite-source-gaps-34.jsonl.gz").read_bytes())
    pin=json.loads((work/"reopened-finite-source-gaps-receipt.json").read_text())
    if sha256(raw).hexdigest()!=pin["sha256"]:raise ValueError("wrong source-gap snapshot")
    out=[];counts=Counter()
    for r in map(json.loads,raw.splitlines()):
        q,l,w=(r[k] for k in ("query","language","word"));tag=q.split(":")[-1]
        plan=POSITIVE.get((tag,l,w));certs=[]
        if plan:
            line,slots,carrier,reason,url=plan
            z,=[a for a in r["reopened"] if a["line"]==line]
            for n in slots:
                s=z["reading_slots"][n]
                if s["slot"]!=n or not s["glosses"] or s["alt_of"] or s["form_of"]:raise ValueError("source slots changed")
                certs.append({"archive_sha256":z["pin"],"line":line,"slot":n,"raw_sha256":z["raw_sha256"],"pos":z["pos"]})
            status="documented_exact_reading_do_not_generalize"
        else:
            url=None; carrier=None;status="insufficient_evidence"
            reason=SPECIAL.get(w)
            if not reason:
                reason=("The exact article exists; the query is a separate normative or grammar key and no identity with an approved family scope is proven. Keep the source without merging keys."
                        if not q.startswith("et11:element:") else
                        "The currently bound exact article lacks independent evidence for this family-specific national correspondence.")
        counts[status]+=1
        out.append({"query":q,"family":q.replace(":element:",":family:",1) if q.startswith("et11:element:") else q,
          "language":l,"word":w,"status":status,"reason":reason,"carrier":carrier,"independent_reference":url,
          "reopened_head_scopes":[[a["pin"],a["line"],a["pos"],a["raw_sha256"]] for a in r["reopened"]],
          "exact_verified_slots":certs,"canonical_membership_changed":False})
    if len(out)!=34:raise ValueError("missing source-gap decisions")
    rec={"pairs":len(out),"states":dict(counts),"exact_verified_readings":sum(len(x["exact_verified_slots"]) for x in out),
        "sha256":dump(work/"finite-source-gap-decisions-34.jsonl.gz",out),"production_changed":False}
    (work/"finite-source-gap-decisions-receipt.json").write_text(json.dumps(rec,indent=2,sort_keys=True)+"\n")
    print(rec)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__);p.add_argument("--work",type=Path,required=True)
    run(p.parse_args().work)
