"""Join productive native-edition proposals without using spelling as exact authority."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256
import gzip
import json
from pathlib import Path
import sys
import unicodedata as U
from intake_stage642 import dump

METHODS={
 "de":{"native_derivation","native_derivation_2hop","native_compound"},
 "ru":{"native_derivation","native_derivation_2hop","native_compound"},
 "es":{"affix","historical"},
}


def read_layers(root):
    lanes=defaultdict(list)
    for lang in sorted(METHODS):
        kind="romance-native-results" if lang=="es" else "explicit-prose-results"
        receipt=json.loads((root/kind/"receipt.json").read_text())
        data=gzip.decompress((root/kind/(lang+"-routes.jsonl.gz")).read_bytes())
        pin=receipt["uncompressed_sha256"][lang] if lang=="es" else receipt["source_outputs"][lang]
        if sha256(data).hexdigest()!=pin:raise ValueError("Source output mismatch")
        for r in map(json.loads,data.splitlines()):
            if (r["language"]!=lang or r["status"]!="candidate_only"
                or not r["query"].startswith("et11:element:")):raise ValueError("Invalid source candidate")
            if r["method"] in METHODS[lang]:
                v=(r["query"],lang,U.normalize("NFC",r["word"]))
                lanes[v].append(r)
    if len(lanes)!=1322:raise ValueError("Incomplete source candidate set")
    return lanes


def run(root,db,proof):
    lanes=read_layers(root)
    intake_pins=json.loads((proof.parent/"first-batch-evidence-receipt.json").read_text())
    data=gzip.decompress(proof.read_bytes())
    if sha256(data).hexdigest()!=intake_pins["output_uncompressed_sha256"]:raise ValueError("first batch proof changed")
    newkeys={(r["family"],r["language"],r["lexeme_id"],r["sense_id"]):r["evidence_status"] for r in map(json.loads,data.splitlines())}
    known=defaultdict(list); blocked=defaultdict(list)
    for q,l,w,u,s,i,source,status in db.execute("""SELECT family,language,word,lexeme_id,sense_id,id,'archival_diagnostic',status
              FROM archival_diagnostic WHERE split='development' AND family IS NOT NULL
              UNION ALL SELECT d.family_id,e.language,e.word,e.lexeme_id,e.sense_id,d.id,'owner_decision',d.status
              FROM owner_decision d JOIN owner_entry e ON d.entry_id=e.id"""):
        if not (u and s):continue
        family=q.replace("et11:family:","et11:element:",1)
        key=(family,l,U.normalize("NFC",w))
        if key not in lanes:continue
        record={"id":i,"lexeme_id":u,"sense_id":s,"origin":source,"recorded_status":status,"first_batch_evidence":newkeys.get((q,l,u,s))}
        known[key].append(record)
        if source=="owner_decision" and status=="excluded":blocked[key].append(i)
    dbtext=[]
    totals=Counter()
    for k,data in sorted(lanes.items()):
        q,l,w=k
        has_prior=any(db.execute(f"SELECT 1 FROM {t} WHERE (query,language,word)=(?,?,?)",k).fetchone()
            for t in ("proposal","owner_proposal","chain.delta","glemm.delta"))
        lane="prior_base_pair" if has_prior else "additional_candidate_pair"
        relevance="blocked_scoped_owner_reading" if blocked[k] else "existing_scope_needs_alignment" if known[k] else "no_prebound_reading"
        totals[l,lane,relevance]+=1
        dbtext.append({"query":q,"language":l,"word":w,"retrieval_lane":lane,"reading_review_lane":relevance,
              "candidate_routes":data,"known_scopes":sorted(known[k],key=lambda x:x["id"]),"explicit_exclusions":sorted(blocked[k]),
              "status":"candidate_only","new_membership_decision":False})
    digest=dump(proof.parent/"productive-native-proposals-1322.jsonl.gz",dbtext)
    out={"status":"candidate_only","candidate_pairs":len(dbtext),
         "by_language_and_lane":[[l,k,r,n] for (l,k,r),n in sorted(totals.items())],
         "closed_test_used":False,"production_changed":False,"uncompressed_sha256":digest}
    (proof.parent/"productive-native-proposals-receipt.json").write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    return out


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("inputs","library","diagnostic","proof"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args()
    sys.path.insert(0,str(a.diagnostic))
    from retrieval import open_snapshot
    with open_snapshot(a.inputs) as db:print(json.dumps(run(a.library,db,a.proof),sort_keys=True))
