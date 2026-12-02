"""Audit exact unaltered-base affix constructions without propagating membership."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import gzip
import json
from pathlib import Path
import re
import sqlite3
from extract_native_readings import recover
from intake_stage642 import dump

PATTERNS={
 ("ly","adj","adv"):r"^(?:in a[n]? )?{base}(?: manner| way| fashion)(?:[.;]|$)",
 ("ness","adj","noun"):r"^(?:the )?(?:state|quality|condition|property)(?: (?:or|and) (?:state|quality|condition|property))* of being {base}(?:[.;]|$)",
 ("less","noun","adj"):r"^(?:without|lacking) (?:a[n]? )?{base}s?(?:[.;]| or |$)",
 ("like","noun","adj"):r"^(?:like|resembling) (?:a[n]? )?{base}s?(?:[.;]| in |$)",
 ("free","noun","adj"):r"^(?:free of|without|lacking) (?:a[n]? )?{base}s?(?:[.;]| or |$)",
 ("able","verb","adj"):r"^(?:capable of being|able to be|that can be) {base}(?:d|ed)?(?:[.;]|$)",
}
LANGS=("de","en","es","fr","it","ru")

def assess(row):
    s=row["source"]; t=s["template"]; a=t["args"]; base=row["base"]; word=row["word"]
    lang=row["language"]; pos=s["pos"]; parent=row["seed"]["source_pos"]
    if t["name"]!="suffix" or a.get("1")!=lang or a.get("2")!=base or a.get("lang2",lang)!=lang:
        return "no_single_native_suffix_template"
    raw=a.get("3")
    if not raw or any(a.get(str(i)) for i in range(4,10)):
        return "complex_template"
    suffix=raw.lstrip("-")
    if word.casefold()!=base.casefold()+suffix.casefold():
        return "base_mutation_or_unverified_boundary"
    if len(s["glosses"])!=1 or not s["glosses"][0]:
        return "multiple_or_missing_exact_readings"
    if lang!="en" or (suffix,parent,pos) not in PATTERNS:
        return "no_validated_scope_pattern_for_this_language_or_affix"
    rule=PATTERNS[suffix,parent,pos].format(base=re.escape(base))
    if not any(re.match(rule,g,re.I) for g in s["glosses"][0]):
        return "literal_definition_does_not_bind_same_base"
    return "one_exact_slot_with_explicit_base"

def run(work, archive):
    inputpath=work/"additional-evidence-triage.jsonl.gz"
    data=gzip.decompress(inputpath.read_bytes())
    rec=json.loads((work/"additional-evidence-triage-receipt.json").read_text())
    if sha256(data).hexdigest()!=rec["output_uncompressed_sha256"]:raise ValueError("queue pin mismatch")
    cohort=[r for r in map(json.loads,data.splitlines()) if r["study_disposition"]=="exact_article_and_known_seed_boundary_pending"]
    if len(cohort)!=794:raise ValueError("expected known anchored first-priority batch")
    ready={};case_results=[]
    with sqlite3.connect((work/"experimental-evidence.sqlite").resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as db:
        for x in cohort:
            key=x["query"],x["language"],x["word"]
            hs=[h for layer,h in x["source_modes"][x["study_disposition"]] if layer=="anchored_wiktionary"]
            reasons=Counter()
            for h in hs:
                raw,=db.execute("""SELECT payload FROM search_evidence WHERE (query,language,word,layer,witness_sha)=(?,?,?,?,?)""",
                                (*key,"anchored_wiktionary",h)).fetchone()
                row=json.loads(raw);base=row["base"];seed=row["seed"];src=row["source"]
                outcome=assess(row);line=src["line"]
                if outcome=="one_exact_slot_with_explicit_base":
                    a=db.execute("SELECT language,word,archive_status,archive_line FROM archive_evidence WHERE id=?",(seed["source_record_id"],)).fetchone()
                    if a is None or a!=(row["language"],base,"confirmed",seed["approved_table_line"]):
                        raise ValueError(f"unbound seed {seed['source_record_id']}")
                    # Stage02 matched seed authority alone does not disambiguate a new homonym.
                    alternatives=db.execute("SELECT count(*) FROM archive_evidence WHERE language=? AND word=? AND archive_status='confirmed'",
                       (row["language"],base)).fetchone()[0]
                    if alternatives!=1:outcome="multiple_approved_seed_scopes"
                    else:ready.setdefault(key,[]).append((line,row,h))
                reasons[outcome]+=1
            if not reasons:raise ValueError("lost structural candidate witnesses")
            case_results.append({"query":key[0],"language":key[1],"word":key[2],"witness_outcomes":dict(reasons),"source_witness_sha256":sorted(hs)})
    bind=defaultdict(list)
    for k,options in ready.items():
        lines={l for l,_,_ in options}
        if len(lines)!=1:continue
        line,row,h=options[0];s=row["source"]
        bind[line].append((k,{"pin":s["sha256"],"raw_sha256":s["raw_sha256"],"language":row["language"],"word":row["word"],"pos":s["pos"]}))
    recovered=recover(archive,bind) if bind else {}
    output=[]
    for k,options in sorted(ready.items()):
        if len({l for l,_,_ in options})!=1:continue
        line,row,h=options[0];a=recovered[line];s=a["senses"]
        if len(s)!=1 or not s[0]["glosses"] or s[0]["form_of"] or s[0]["alt_of"]:
            continue
        if s[0]["glosses"]!=row["source"]["glosses"][0]:raise ValueError("gloss drift")
        output.append({"query":k[0],"language":k[1],"word":k[2],"evidence_route":row,"search_witness_sha256":h,
          "source_reading":{"archive_sha256":a["archive_sha256"],"raw_sha256":a["raw_sha256"],"line":line,"slot":s[0]["slot"],"glosses":s[0]["glosses"]},
          "status":"qualified_for_finite_review_not_confirmed"})
    positives={tuple(x[k] for k in ("query","language","word")) for x in output}
    for r in case_results:
        r["finite_review_candidate"]=tuple(r[k] for k in ("query","language","word")) in positives
    result={"scope":"794 exact anchored article pairs, diff only","worklist":len(case_results),"qualified_precision_cases":len(output),
            "candidate_output_sha256":dump(work/"exact-affix-candidates.jsonl.gz",output),
            "all_cases_output_sha256":dump(work/"exact-affix-tested-794.jsonl.gz",case_results),
            "membership_changes":0,"closed_test_used":False,"production_changed":False}
    (work/"exact-affix-gate-receipt.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print(result)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--work",type=Path,required=True)
    p.add_argument("--english",type=Path,required=True)
    a=p.parse_args()
    run(a.work,a.english)
