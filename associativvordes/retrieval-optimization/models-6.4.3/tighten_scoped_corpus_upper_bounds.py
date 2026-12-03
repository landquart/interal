"""Bound scope-level competition within positive reconciled corpus POS strata."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
import gzip,json
from hashlib import sha256
from pathlib import Path
from inventory_model_frequency_scopes import BASE_LOCK,digest,dump,sql
from review_frequency_model_frontier import recalc
from recover_dlex_tagged_lemma_frequency import SID

COLLECTIONS=(
 ("corpes-original-lemma-pos-scopes.jsonl.gz","corpes-original-lemma-pos-receipt.json","pos_scope_sha256",
  "source_status","reconciled_labeled_lemma_POS","approved_source_id","positive_lemma_POS_ipm","word"),
 ("corpus-pos-observations.jsonl.gz","corpus-pos-recovery-receipt.json","scope_pos_observations_sha",
  "source_status","narrower_pos_stratum_without_lexeme_identity","approved_source_id","measured_stratum_ipm","word"),
 ("lexique-book-pos-scope-observations.jsonl.gz","lexique-book-pos-receipt.json","_from_receipt",
  "status","narrower_book_pos_stratum","book_source","pos_candidate_ipm","lemma"),
 ("dlex-v2/dlex-tagged-lemma-pos-scopes.jsonl.gz","dlex-v2/dlex-tagged-lemma-pos-receipt.json","sha256",
  "condition","verified_exact_case_with_narrower_requested_pos",None,"raw_selected_pos_ipm","word"),
 ("sharoff-ru-pos-scope-observations.jsonl.gz","sharoff-ru-pos-receipt.json","sha256_decompressed_jsonl",
  "source_status","narrower_tag_observation","approved_source_id","measured_tag_ipm","word"),
)
def run(work,base,repo):
    if digest(base)!=BASE_LOCK:raise ValueError("scope snapshot changed")
    cfg={x["id"]:x for x in json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"]}
    import sys
    sys.path.insert(0,str(repo/"evaluation-stage-3.3"))
    import reference as decimal_oracle
    clip=defaultdict(dict);status=Counter()
    with sql(base) as db:
        archive={i:(f,l,w,x,s) for i,f,l,w,x,s in db.execute(
          "SELECT id,family,language,word,lexeme_id,sense_id FROM archival_diagnostic")}
        lookup={(l,w):json.loads(p) for l,w,p in db.execute("SELECT language,word,payload FROM spelling_frequency WHERE mode='exact'")}
    for name,receipt,sha,key,state,source,val,wkey in COLLECTIONS:
        blob=gzip.decompress((work/name).read_bytes())
        pin=json.loads((work/receipt).read_text())
        if sha=="_from_receipt":
            verified=next((v for k,v in pin.items() if isinstance(v,str) and len(v)==64 and v==sha256(blob).hexdigest()),None)
        else:verified=pin.get(sha)
        if not verified or sha256(blob).hexdigest()!=verified:raise ValueError(f"typed evidence digest mismatch: {name}")
        for x in map(json.loads,blob.splitlines()):
            if x.get(key)!=state:continue
            i="et11:membership:"+x["archive_id"];src=x[source] if source else SID
            f,l,w,lex,sense=archive[i]
            if (x.get("family"),x[wkey],x["lexeme_id"],x["sense_id"])!=(f,w,lex,sense):
                raise ValueError("different exact membership or lexeme")
            y=lookup.get((l,w)); n=float(x[val])
            if not y:
                status[src,"no_matching_frozen_spelling_profile"]+=1;continue
            observations=[p for p in y["observations"] if p["source"]==src]
            if len(observations)!=1:raise ValueError("not a configured source")
            o,=observations
            if any(q["match"]!="exact" for q in o["hits"]):
                status[src,"unresolved_raw_spelling_variants_retained"]+=1;continue
            old=o["upper_IPM"]
            if old is None or not any(q["spelling"]==w for q in o["hits"]):
                status[src,"literal_positive_approved_scope_not_yet_proven"]+=1;continue
            if n<=0 or n>=old:
                status[src,"does_not_strictly_narrow_approved_lexeme_ceiling"]+=1;continue
            if src in clip[i]:raise ValueError("unexpected repeated raw stratum evidence")
            clip[i][src]=(n,old,name)
            status[src,"positive_reconciled_POS_upper_only"]+=1
    out=[]
    for i,v in sorted(clip.items()):
        f,l,w,lex,sense=archive[i]
        pp=lookup[l,w]["observations"]
        original=[dict(source=x["source"],ipm=[0,None if any(q["match"]!="exact" for q in x["hits"]) else x["upper_IPM"]]) for x in pp]
        next_=[{**x,"ipm":[0,v[x["source"]][0]]} if x["source"] in v else x for x in original]
        prev,_=recalc(original,cfg)
        newer,_=recalc(next_,cfg)
        known={x["source"]:cfg[x["source"]]["category"] for x in next_}
        oracle=decimal_oracle.frequency(known,{x["source"]:dict(state="ambiguous",lo=x["ipm"][0],hi=x["ipm"][1]) for x in next_})
        if any(abs(float(x)-y)>1e-9 for x,y in zip(oracle["F"],newer)):raise ValueError("independent Decimal mismatch")
        if not 0<=newer[1]<=prev[1]+1e-12 or newer[0]!=0:raise ValueError("source bound direction")
        if newer[1]<prev[1]-1e-10:status[l,"weighted_F_ceiling_narrowed"]+=1
        out.append(dict(scope=i,family=f,language=l,word=w,lexeme=lex,sense=sense,prior_safe_F_bound=prev,POS_upper_F_bound=newer,
          positive_POS_caps_only={s:dict(raw_POS_upper_IPM=n,prior_approved_spelling_upper_IPM=old,evidence=file) for s,(n,old,file) in v.items()},
          standalone_lexeme_frequency_lower_proven=False,sense_frequency_asserted=False,published_F_replaced=False))
    r=dict(reconciled_positive_POS_scope_records=len(out),strict_weighted_F_upper_reductions=sum(x["POS_upper_F_bound"][1]<x["prior_safe_F_bound"][1]-1e-10 for x in out),
        source_and_effect_counts=[[k,s,n] for (k,s),n in sorted(status.items())],
        output_sha256=dump(work/"reconciled-positive-POS-scope-ceilings.jsonl.gz",out),
        independently_verified_POS_F_bounds=len(out),approved_spelling_aggregate_changes=0,automatically_set_representatives=0,production_changed=False)
    (work/"reconciled-positive-POS-scope-ceilings-receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","base","repo"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.base,a.repo)
