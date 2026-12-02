"""One auditable record per added search pair, never a word-wide membership decision."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
from intake_stage642 import dump

TARGETS={
 "finite_gap":("finite-source-gap-decisions-34.jsonl.gz","finite-source-gap-decisions-receipt.json","sha256"),
 "affix":("exact-affix-tested-794.jsonl.gz","exact-affix-gate-receipt.json","all_cases_output_sha256"),
 "graph":("rebound-graph-evidence-12059.jsonl.gz","rebound-graph-evidence-receipt.json","output_uncompressed_sha256"),
 "typed_carrier_review":("exact-carrier-family-edges-29.jsonl.gz","exact-carrier-family-edges-receipt.json","sha256"),
 "carrier":("full-carrier-reopening-4488.jsonl.gz","full-carrier-reopening-receipt.json","output_uncompressed_sha256"),
 "multihop":("multihop-reopened-articles.jsonl.gz","multihop-reopened-articles-receipt.json","uncompressed_sha256"),
 "singlehop":("one-hop-historical-donor-review-1034.jsonl.gz","one-hop-historical-donor-review-receipt.json","uncompressed_sha256"),
 "glemm":("glemm-definition-route-replay.jsonl.gz","glemm-definition-route-receipt.json","output_uncompressed_sha256"),
 "glemm_dictionary":("glemm-independent-article-readings.jsonl.gz","glemm-independent-article-receipt.json","sha256"),
 "nested":("exact-article-candidate-coverage-759.jsonl.gz","nested-article-route-receipt.json","coverage_sha256"),
 "historical_native":("supplementary-historical-native-bytes.jsonl.gz","supplementary-historical-native-receipt.json","sha256"),
 "historical_note":("supplementary-historical-scopes.jsonl.gz","supplementary-historical-scopes-receipt.json","sha256")
}
def study(work,colors):
    f,r,k=colors
    b=gzip.decompress((work/f).read_bytes())
    sha=json.loads((work/r).read_text())[k]
    if sha256(b).hexdigest()!=sha:raise ValueError(f"study digest mismatch: {f}")
    return b,sha

def key(x):
    return tuple(x[k] for k in ("query","language","word"))

def q_from_f(s):
    return s.replace(":family:",":element:",1) if s.startswith("et11:family:") else s

def classify(r,details,actual):
    primary=r["study_disposition"]
    if actual:return "exact_article_scope_has_separate_status_do_not_generalize"
    if r["known_positive_ids"] or r["known_exclusion_ids"]:return "preserve_exact_archive_ids_without_spelling_transfer"
    if "finite_gap" in details:return "finite_exact_source_gap_reviewed_no_new_scope"
    if "glemm_dictionary" in details:return "morphology_and_dictionary_replayed_without_exact_positive_scope"
    if "nested" in details:return "article_evidence_replayed_boundary_or_reading_not_yet_unique"
    if "multihop" in details:return "directed_chain_replayed_no_certified_boundary"
    if "singlehop" in details:return "historical_head_replayed_no_certified_boundary"
    if "typed_carrier_review" in details:return "cited_typed_component_or_registered_route_is_outside_query_scope"
    if "carrier" in details:return "exact_title_or_etymdb_id_not_an_exact_reading"
    if "graph" in details:return "no_independent_terminal_lexical_sense"
    if "affix" in details:return "exact_formation_screen_did_not_yield_a_certified_reading"
    if "glemm" in details or "historical_note" in details:return "supplementary_paragraph_or_morphology_not_sufficient"
    return primary

def run(work):
    raw,base_digest=study(work,("additional-evidence-triage.jsonl.gz","additional-evidence-triage-receipt.json","output_uncompressed_sha256"))
    index={key(x):x for x in map(json.loads,raw.splitlines())}
    if len(index)!=16971:raise ValueError("unexpected expanded universe")
    details=defaultdict(lambda:defaultdict(list)); check={}
    for name,descriptor in TARGETS.items():
        data,sha=study(work,descriptor); check[name]=sha
        for i,x in enumerate(map(json.loads,data.splitlines()),1):
            k=key(x)
            if k not in index:continue
            status=(x.get("second_source_status") or x.get("route_status") or x.get("lane") or x.get("status")
                       or x.get("disposition") or x.get("boundary_lane") or x.get("forward_lane")
                       or x.get("state") or x.get("carrier_audit_status") or x.get("witness_outcomes") or x.get("nested_source_statuses"))
            details[k][name].append([i,status])
    actual=defaultdict(list)
    with sqlite3.connect((work/"experimental-evidence.sqlite").resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as d:
        for table in ("source_article_slot","english_affix_reading","extended_article_reading"):
            for f,l,w,h,n,i,s in d.execute(f"SELECT exact_family,language,word,archive_sha,line,slot,status FROM {table}"):
                k=(q_from_f(f),l,w)
                if k in index:actual[k].append({"table":table,"family":f,"article_archive_sha256":h,"line":n,"slot":i,"state":s})
    out=[]; census=Counter();articles=Counter()
    for k in sorted(index):
        r=index[k];n=details[k];a=actual[k]
        dis=classify(r,n,a);census[k[1],dis]+=1
        for x in a:articles[k[1],x["state"]]+=1
        out.append({"query":k[0],"language":k[1],"word":k[2],"screen_disposition":dis,
                    "reasons_are_pair_level_not_lexeme_decisions":True,"original_study_reason":r["reason"],
                    "source_layer_witnesses":r["source_modes"],"old_exact_inclusion_ids":r["known_positive_ids"],
                    "old_exact_exclusion_ids":r["known_exclusion_ids"],"independently_addressed_article_slots":a,
                    "study_ledger_scopes":dict(n),"published_membership_changed":False})
    lanes=dict(Counter(x["screen_disposition"] for x in out))
    publication={}
    for language in ("de","en","es","fr","it","ru"):
        name=f"added-pair-scope-{language}.jsonl.gz"
        selected=[{"q":x["query"],"word":x["word"],"screen":x["screen_disposition"],
                   "article_slots":len(x["independently_addressed_article_slots"]),
                   "witness_source_classes":sorted(x["source_layer_witnesses"]),
                   "study_ledgers":sorted(x["study_ledger_scopes"])} for x in out if x["language"]==language]
        publication[language]={"file":name,"sha256":dump(work/name,selected),"rows":len(selected)}
    report={"stage":"6.4.2","scope":"added search pairs only, not all possible words or senses","pairs":len(out),
       "base_input_sha256":base_digest,"study_input_sha256":check,"by_disposition":lanes,
       "by_language_and_pair_disposition":[[l,s,n] for (l,s),n in sorted(census.items())],
       "article_slots_by_language_and_status":[[l,s,n] for (l,s),n in sorted(articles.items())],
       "output_sha256":dump(work/"added-pair-evidence-census-16971.jsonl.gz",out),
       "published_scope_projection":publication,
       "completed_independent_linguistic_validation":False,"published_membership_changes":0}
    (work/"added-pair-evidence-census-receipt.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print({k:v for k,v in report.items() if k in ("pairs","by_disposition","output_sha256")})

if __name__=="__main__":
    p=ArgumentParser(description=__doc__);p.add_argument("--work",type=Path,required=True)
    run(p.parse_args().work)
