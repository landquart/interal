"""Decide the finite dual-source forms without transferring archived readings."""
from argparse import ArgumentParser
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path
from intake_stage642 import dump

DECISIONS={
 "perfectionnisme":(True,"perfection","The one reading explicitly refers to perfection as the standard; perfec-/perfect- boundary is intact."),
 "antifracturaire":(True,"fracture","The definition concerns preventing a physical fracture, retaining fractur- in both word sources."),
 "cofonder":(False,"fonder","The archive anchor names laying foundations of a building, while the present candidate is jointly founding an entity."),
 "progressista":(True,"progresso","The exact adjectival definition cites advancement and innovation and preserves progress-."),
 "antirejet":(False,"rejet","Archived rejection is an act; the retrieved specific head gloss says the rejected thing. The medical process is not identical and needs a different source scope."),
 "pregiudizievolmente":(True,"pregiudizievole","The cited manner means harm or prejudice and carries the exact certified adjective's stem."),
 "Dampflokomotive":(True,"Lokomotive","A steam-powered locomotive retains the identical railway noun."),
 "Elektrolokomotive":(True,"Lokomotive","An electric locomotive retains the identical railway noun."),
 "maniküren":(True,"Maniküre","The verbal definition expressly means performing a manicure, preserving the established mani- carrier."),
 "incommensurabilmente":(True,"incommensurabile","The adverb uses the same measurement-related meaning and the intact commensur- component."),
 "automobilisme":(True,"automobile","The recorded sense involves travel by motor vehicle and matches the automotive adjective's modern component."),
 "remobiliser":(False,"mobiliser","The gloss does not identify renewed activation of mental or physical forces, rather than a separately attested military mobilisation sense."),
 "nazionalmente":(True,"nazionale","The modern adverb is in a national capacity; the independent article covers the single scope. The second GLeMM definition is not imported as a second modern sense."),
 "heteroquestionnaire":(True,"questionnaire","The exact term is a questionnaire on a specific subject; the certified survey-form base is unchanged."),
 "postquestionnaire":(True,"questionnaire","The time relation modifies the same questionnaire/survey form after a task."),
 "prequestionnaire":(True,"questionnaire","The time relation modifies the same questionnaire/survey form before a task."),
 "Vizerektor":(False,"Rektor","The exact source covers vice-rectors generally; it does not identify the archived German primary/secondary school rector as distinct from the university sense."),
 "contrattamente":(True,"contratto","The muscular tension sense binds the exact contraction manner reading and keeps contratt-, not the contract noun."),
 "rerévoquer":(False,"révoquer","The repeated revocation gloss does not uniquely select dismissal from a post as opposed to cancelling a legal act."),
}

def run(work):
    data=gzip.decompress((work/"finite-glemm-reading-context-19.jsonl.gz").read_bytes())
    prep=json.loads((work/"finite-glemm-reading-context-receipt.json").read_text())
    if sha256(data).hexdigest()!=prep["sha256"]:raise ValueError("finite scope changed")
    pins=json.loads((work/"multihop-reopened-articles-receipt.json").read_text())["source_pins"]
    out=[]
    for r in map(json.loads,data.splitlines()):
        w,l=r["word"],r["language"]; yes,title,reason=DECISIONS[w];s=r["locator"]
        if (r["exact_base_source"]["word"],r["exact_terminal_source"]["word"])!=(title,w):raise ValueError("exact source word drift")
        sl,=s["target_slots"]
        out.append({"query":r["query"],"family":r["query"].replace(":element:",":family:",1),
          "language":l,"word":w,"source_reading":{"archive_sha256":pins[l],"raw_sha256":s["target_sha256"],"line":s["target_line"],"slot":sl,
            "pos":r["exact_terminal_source"]["pos"],"template_slot":s["template_slot"]},
          "prior_scope":r["archive_scope"],"morphology_locators":[(x["archive_line"],x["raw_sha256"]) for x in r["glemm"]],
          "reason":reason,"evidence_status":"confirmed_documentary_current_correspondence" if yes else "insufficient_evidence",
          "published_membership_changed":False,"official_scope_id_assigned":False})
    if len(out)!=len(DECISIONS):raise ValueError("lost decisions")
    receipt={"records":len(out),"states":dict(Counter(x["evidence_status"] for x in out)),
      "sha256":dump(work/"finite-glemm-reading-decisions-19.jsonl.gz",out),"canonical_changes":0}
    (work/"finite-glemm-reading-decisions-receipt.json").write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n")
    print(receipt)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__);p.add_argument("--work",type=Path,required=True)
    run(p.parse_args().work)
