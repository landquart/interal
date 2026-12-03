"""Use exact whole-input replay plus ordinary singular lexical identities.

Only a documented lowercase single lexical wordform earns a positive lower
bound; an isolated-model POS is never a corpus-level tag. A broad approved
lemma amount is the ceiling, not an exact count of the intended sense.
"""
from argparse import ArgumentParser
from decimal import Decimal
from collections import Counter
import gzip,json,tarfile
from hashlib import sha256
from pathlib import Path
from audit_stanza_spanish_wordform_mass import RAW,MIN,SOURCE,DEN,ipm,read
from inventory_model_frequency_scopes import digest,dump

SCOPES={"695":"audición","704":"auditoría","12386":"valor","12396":"evaluación"}
DICT={"audición":"audici%C3%B3n","auditoría":"auditor%C3%ADa","valor":"valor","evaluación":"evaluaci%C3%B3n"}
def run(work,original,filtered):
    if (digest(original),digest(filtered))!=(RAW,MIN):raise ValueError("wrong inherited input")
    whole=json.loads((work/"stanza-es-contributors-full-receipt.json").read_text())
    if not whole["complete_input_replayed"] or whole["wordform_rows_processed"]!=101981:
        raise ValueError("whole preserved cleaned source needs exact replay")
    b=gzip.decompress((work/"stanza-es-contributors-full.jsonl.gz").read_bytes())
    if sha256(b).hexdigest()!=whole["wordform_map_sha256"]:raise ValueError("changed model contribution file")
    c=list(map(json.loads,b.splitlines()))
    with tarfile.open(original,"r:gz") as z:
        f=z.extractfile("es_wordlist.json")
        if f is None:raise ValueError("wrong original raw SLR21")
        raw=json.load(f)
    table=read(filtered);rows=[];stats=Counter()
    for i,w in sorted(SCOPES.items()):
        lane=whole["reviewed_heads"][w]
        did=[x for x in c if x["lemma"]==w]
        nouns=[x for x in did if x["surface"]==w]
        if lane["approved_ipm"] is None or Decimal(str(lane["focused_or_full_replay_ipm"]))!=Decimal(lane["approved_ipm"]):
            reason="approved_lemma_total_not_exact_under_full_reconstruction"
        elif Decimal(lane["approved_ipm"])!=sum(Decimal(x["wordform_ipm"]) for x in did):
            reason="approved_total_does_not_equal_recorded_contributors"
        elif len(nouns)!=1 or nouns[0]["wordform_rank"]!=table[w][0] or nouns[0]["singleton_predicted_POS"]!="NOUN":
            reason="reviewed_singular_does_not_replay_to_exact_noun"
        else:reason="positive_singular_lexical_lower_proven"
        stats[reason]+=1
        if reason!="positive_singular_lexical_lower_proven":continue
        aggregate=sum(v for s,v in raw.items() if s.lower()==w)
        cleaned_count=int(round(Decimal(table[w][1])*DEN/Decimal(1_000_000)))
        removed=aggregate-cleaned_count
        if removed<0 or removed>=raw[w]:raise ValueError("inconsistent case-preserved count")
        lower=raw[w]-removed
        row=dict(archive_id=i,word=w,source=SOURCE,dictionary="https://dle.rae.es/"+DICT[w],
          proof_status=reason,original_raw_lowercase_count=raw[w],original_folded_count=aggregate,original_cleaned_folded_count=cleaned_count,
          cleaning_uncertain_case_count=removed,confirmed_lowercase_singular_loci=nouns,
          actual_lexical_source_IPM=[float(ipm(lower)),float(lane["approved_ipm"])],
          entire_lemma_allocated_to_single_sense=False,ranking_override=False)
        rows.append(row)
    receipt=dict(scopes=len(rows),elements_reviewed=len(SCOPES),replay_prerequisite="complete_input_exact_contributor_total",
           exact_noun_scope_licensed_by_dictionary_not_stanza=True,all_coverage_or_formula_changes=False,production_changed=False,
           status_counts=dict(stats),output_sha256=dump(work/"stanza-es-verified-singular-lexical-bounds.jsonl.gz",rows))
    (work/"stanza-es-verified-singular-lexical-bounds-receipt.json").write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n")
    print(receipt,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","original","filtered"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args();run(a.work,a.original,a.filtered)
