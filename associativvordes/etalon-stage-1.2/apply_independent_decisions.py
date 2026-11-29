import argparse, collections, hashlib, json
from pathlib import Path
def read(p): return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l]
def write(p, rows): p.write_text("".join(json.dumps(r,ensure_ascii=False,sort_keys=True)+"\n" for r in rows),encoding="utf-8")
def main():
    p=argparse.ArgumentParser()
    for name in ("database","audit","frequency","output"): p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    d=a.database
    decisions=json.loads(Path(__file__).with_name("independent_decisions.json").read_text(encoding="utf-8"))["decisions"]
    original=read(d/"memberships.jsonl")
    memberships={r["id"]:r for r in original}
    lexemes={r["id"]:r for r in read(d/"lexemes.jsonl")}
    senses={r["id"]:r for r in read(d/"senses.jsonl")}
    families={r["id"]:r for r in read(d/"families.jsonl")}
    frequency={r["membership_id"]:r for r in read(a.frequency/"conditional_frequency_aggregates.jsonl")}
    exclusions={r["membership_id"]:r for r in read(a.frequency/"frequency_only_exclusion_review.jsonl")}
    assert len(memberships)==len(original)==13240
    by_id={r["membership_id"]:r for r in decisions}
    assert len(by_id)==len(decisions)==len({r["id"] for r in decisions})
    counts=collections.Counter()
    records=[]; history=[]
    for mid, old in sorted(memberships.items()):
        r=dict(old)
        r["original_status"]=old["status"]
        r["independent_status"]="not_reviewed"
        r["independent_evidence"]=[]
        if mid in by_id:
            q=by_id[mid]; l=lexemes[old["lexeme_id"]]; s=senses[old["sense_id"]]
            assert all(old[k]==v for k,v in q["old"].items())
            assert q["family_id"] in families and old["family_label_id"]==q["family_id"]
            assert (l["language"],l["lemma_candidate"],l["pos"],s["gloss"])==(q["language"],q["lemma"],q["pos"],q["source_gloss"])
            assert mid in exclusions and frequency[mid]["scientific_selection_allowed"] is False
            assert q["new"]["model_id"] is None
            assert all(e["url"].startswith("https://www.duden.de/") and e["locator"] and e["relation"] for e in q["sources"])
            r.update(q["new"])
            r["independent_status"]="confirmed"
            r["independent_evidence"]=q["sources"]
            r["independent_correspondence"]=q["correspondence"]
            r["independent_sense"]=q["sense"]
            r["independent_lemma_identity"]="dictionary_headword_and_pos_verified; canonical reconciliation pending"
            r["model_status"]=q["model_status"]
            r["calculation_selection_certified"]=False
            r["A_min"]=r["A_max"]=r["P_min"]=r["P_max"]=None
            r["sense_IPM"]=None
            counts[(q["family_id"],q["language"])]+=1
            history.append({"decision_id":q["id"],"membership_id":mid,"old_record":old,"new_record":r,"error_class":q["error_class"],"derivation":q["derivation"],"affected_entities":[mid,old["lexeme_id"],old["sense_id"],q["family_id"]],"calculation_consequence":q["calculation_consequence"],"conditional_frequency":frequency[mid]})
        records.append(r)
    assert len(history)==len(decisions)
    report=read(a.audit/"family_language_report.jsonl")
    for r in report:
        n=counts[(r["family_label_id"],r["language"])]
        r["independently_confirmed"]+=n
        r["independent_not_reviewed"]-=n
        r["independently_restored_memberships"]=n
        assert r["independent_not_reviewed"]>=0
    a.output.mkdir(parents=True,exist_ok=False)
    write(a.output/"effective_memberships.jsonl",records)
    write(a.output/"independent_change_history.jsonl",history)
    write(a.output/"effective_family_language_report.jsonl",report)
    write(a.output/"independent_review_queue.jsonl",[{"membership_id":r["id"],"status":"not_reviewed","reason":"Independent sense/form/etymology decision remains required."} for r in records if r["independent_status"]=="not_reviewed"])
    result={"version":"1.2-checkpoint.1","source_records":len(original),"source_families":len(families),"source_rows_lost":0,"independently_confirmed":len(history),"independently_excluded":0,"independently_not_reviewed":len(original)-len(history),"restored_full_family_memberships":len(history),"new_calculation_representatives":0,"calculation_selection_certified":False,"release_status":"blocked_pending_independent_linguistic_review"}
    (a.output/"report.json").write_text(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2)+"\n")
    sums={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(a.output.iterdir())}
    (a.output/"SHA256SUMS.json").write_text(json.dumps(sums,sort_keys=True,indent=2)+"\n")
    print(json.dumps(result,ensure_ascii=False,sort_keys=True))
if __name__=="__main__": main()
