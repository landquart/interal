"""One join of exact historical pivots already verified in a family against unresolved readings."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from pathlib import Path
import json
from inventory_stage643_exact_remaining_work import locked
from inventory_model_frequency_scopes import dump
from reopen_classical_model_chains import read_classical,latin

OUT="stage643-verified-pivot-reuse-queue"
NOMINAL_SUFFIX="-nominalization"
ACTIVE={"exact_confirmed_archive_scope","prior_owner_working_scope","owner_accepted"}

def make_queue(verified, remaining, archive_groups, latin_records):
    # A model's cited ancestry can contain many roots. Match only the
    # specific pivot named by its stable key, never every mentioned ancestor.
    index=defaultdict(set)
    for r in verified:
        model=r["documented_model"]
        if r["authority"] not in ACTIVE or not model:
            continue
        model_tail=model.split(":",4)[-1]
        if not model_tail.startswith("latin-pivot:"):
            continue
        head=latin(model_tail.removeprefix("latin-pivot:").removesuffix(NOMINAL_SUFFIX))
        if not head.isalpha() or len(latin_records.get(head,[]))!=1:
            continue
        locus=latin_records[head][0]
        if not locus["stated_parent_keys"] and not locus["documentary_etymon_text"]:
            # An independently assigned noun may exist but we require an
            # explicit historical cue to prioritize reuse for unresolved cases.
            continue
        # The exact published binding needs to cite this Latin entry, rather
        # than only encode an evocative string in the experimental model ID.
        digest=locus["byte_sha256"]; key=locus["entry"]
        rendered=json.dumps(r["evidence_locators"],ensure_ascii=False)
        if ('"'+key+'"') not in rendered or ('"'+digest+'"') not in rendered:
            continue
        index[r["family"],key,digest].add((r["language"],r["scope"],model_tail))
    out=[]; contested=0
    for a,r in remaining:
        # Keep a modern exact, uniquely anchored reading separate from the
        # historical source. A source hit alone can never bind a new model.
        if (a["word"],a["lexeme"],a["sense"])!=(r["word"],r["lexeme"],r["sense"]):
            raise ValueError("unscoped historical candidate")
        if not a.get("native_locus") or not a.get("archived_pos"):
            continue
        yields=defaultdict(set)
        for e in a["classical_chain"]:
            for lang,origin,tail in index.get((r["family"],e["entry"],e["byte_sha256"]),()):
                yields[(e["entry"],e["byte_sha256"],tail)].add((lang,origin))
        if len(yields)!=1:
            contested+=len(yields)>1
            continue
        (pivot,pin,tail),seeds=next(iter(yields.items()))
        out.append(dict(scope=r["scope"],word=r["word"],language=r["language"],family=r["family"],
              old_model=archive_groups[r["scope"]], POS=a["archived_pos"],exact_native_locus=a["native_locus"],
              exact_shared_latin_entry=[pivot,pin],previous_documented_scopes=sorted(seeds),
              model_to_review=f"stage643:model:{r['family'].split(':')[-1]}:{r['language']}:{tail}",
              same_language_independent_seed=any(lang==r["language"] for lang,_ in seeds),
              recipient_word_and_sense_must_be_verified=True,frequency_not_copied=True))
    out.sort(key=lambda r:(not r["same_language_independent_seed"],-len(r["previous_documented_scopes"]),r["family"],r["language"],r["scope"]))
    return out, len(index), contested

def run(w,native,source):
    allowed={r["id"] for q in locked(w,"archival-model-scopes-4362.jsonl.gz","scope-intake-receipt.json","scope_sha256")
             for r in q["archive_scope_rows"] if r["input_partition"]=="development"}
    scope={}; group_scopes={}
    for g in locked(w,"stage643-exclusive-outstanding-evidence.jsonl.gz","stage643-exclusive-outstanding-evidence-receipt.json","output_sha256"):
        if g["first_actual_blocker"]!="earliest_model_documentation_needed":continue
        members=set(g["scopes_awaiting_current_formative_proof"])
        for i in members & allowed:
            if i in scope:raise ValueError("archive scope counted twice")
            scope[i]=g["old_model"]
        group_scopes[g["old_model"]]=members
    ledger={r["scope"]:r for r in locked(w,"integrated-model-scope-evidence.jsonl.gz","integrated-model-scope-evidence-receipt.json","scope_sha256")
            if r["scope"] in allowed}
    q=[(a,ledger[a["archive_id"]]) for a in locked(native,"classical-exact-model-route-evidence.jsonl.gz","classical-model-route-receipt.json","exact_route_sha256")
       if a["archive_id"] in scope and a["classical_chain"] and a["archive_id"] in ledger and ledger[a["archive_id"]]["authority"] in ACTIVE]
    rows,n,conflicts=make_queue(ledger.values(),q,scope,read_classical(source))
    reached=defaultdict(set)
    for r in rows:reached[r["old_model"]].add(r["scope"])
    receipt=dict(development_formation_scopes=len(scope),exact_native_and_linked_classical_scopes_screened=len(q),
        independently_attested_unique_pivot_keys=n,exact_anchor_readings_to_review=len(rows),
        whole_groups_with_pivot_leads_for_each_remaining_scope=sum(set(v)==group_scopes[k] for k,v in reached.items()),
        ambiguous_multi_pivot_scopes_held=conflicts,review_count_by_language=dict(sorted(Counter(r["language"] for r in rows).items())),
        protected_validation_labels_accessed=False,automatic_formation_model_or_frequency_decisions=0,production_changed=False,
        private_exact_pivot_queue_sha256=dump(w/(OUT+".jsonl.gz"),rows))
    (w/(OUT+"-receipt.json")).write_text(json.dumps(receipt,sort_keys=True,indent=2)+"\n")
    print(receipt)
if __name__=="__main__":
    p=ArgumentParser()
    for arg in ("work","native","source"):p.add_argument("--"+arg,type=Path,required=True)
    a=p.parse_args()
    run(a.work,a.native,a.source)
