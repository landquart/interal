#!/usr/bin/env python3
"""Read-only delta verification of every original English D415 identity/UPOS pair."""
import argparse,collections,csv,json
from pathlib import Path
import stage1_build as base

def table(p):
 c={}
 with p.open() as f:
   for r in csv.DictReader(f,delimiter='\t'):
      k=r['lemma'],r['upos'];assert k not in c;c[k]=int(r['count'])
 return c

def run(index,baseline,revised,original,out):
 a=table(baseline);b=table(revised);r=json.loads(original.read_bytes());assert r['index_sha256']==base.strong(index) and r['stage6_input_sha256']==base.strong(baseline)
 ab={l for l,p in a};bb={l for l,p in b};id0=set();families=set();d=collections.Counter();states=collections.Counter();tag=collections.Counter()
 for q in csv.DictReader(index.open(),delimiter='\t'):
    i=(q['lemma_id'],q['sense_id']);f=q['family_id'];l=q['lemma'];u=q['upos'];k=l,u
    assert i not in id0 and all(x.strip() for x in i);id0.add(i)
    if f.strip():families.add(f)
    else:
       assert q['disposition']=='not_in_working_register';d['rows_without_family_in_working_register']+=1
    oa=l in ab;ob=l in bb;pa=k in a;pb=k in b
    d['records']+=1;states['baseline_form']+=oa;states['candidate_form']+=ob;states['baseline_same_pos']+=pa;states['candidate_same_pos']+=pb
    states['form_state_changed']+=oa!=ob;states['POS_state_changed']+=pa!=pb
    if a.get(k,0)!=b.get(k,0):d['records_for_which_same_lemma_pos_global_count_changed']+=1;tag['same_pos_count_changed_'+u]+=1
 assert len(families)==112 and len(id0)==d['records']==1748 and d['rows_without_family_in_working_register']==153
 assert r['index_overlap_diagnostics']['lemma_string_exact']==states['baseline_form'] and r['index_overlap_diagnostics']['exact_lemma_and_pos_no_sense_binding']==states['baseline_same_pos']
 o={'snapshot_name':'D415 development snapshot, English records read-only','index_snapshot_sha256':base.strong(index),'original_same_comparator_receipt_sha256':base.strong(original),'baseline_pair_tsv_sha256':base.strong(baseline),'revised_pair_tsv_sha256':base.strong(revised),
    'verified_unique_D415_lexeme_meaning_records':len(id0),'verified_distinct_D415_families':len(families),'baseline_and_revised_comparisons':dict(states),'records_with_changed_existing_same_pos_frequency':dict(d),'aggregate_by_tag':dict(tag),
    'form_and_pos_match_does_not_bind_sense':True,'index_never_written':True}
 base.put_json(out,o);print(base.dump(o),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('index','baseline','revised','original','out'):p.add_argument('--'+n,type=Path,required=True)
 q=p.parse_args();run(q.index,q.baseline,q.revised,q.original,q.out)
