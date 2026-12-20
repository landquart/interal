#!/usr/bin/env python3
"""Second clean Stage 6 build; prove release bytes independent of the working reduction DB."""
import argparse,json,tempfile
from pathlib import Path
import reduce_stage6 as rr
import stage1_build as base

def main():
 a=argparse.ArgumentParser()
 for k in ('stage6','stage5','counts','stage2-manifest','work','out'):
    a.add_argument('--'+k,type=Path,required=True)
 q=a.parse_args();one=json.loads((q.stage6/'stage6-receipt.json').read_bytes())
 if one['stage2_manifest_sha256']!=base.strong(q.stage2_manifest):raise ValueError('incompatible original build')
 dt=Path(tempfile.mkdtemp(prefix='stage6-confirm-',dir=q.work));out=dt/'second'
 rr.sqlite_result(out,q.counts,q.stage5,q.stage2_manifest,dt/'reduce.sqlite')
 two=json.loads((out/'stage6-receipt.json').read_bytes())
 if two!=one:raise ValueError('repeated build receipts differ')
 names=sorted(set(one['artifact_sha256'])|{'stage6-receipt.json'})
 h={}
 for f in names:
    h[f]=base.strong(out/f)
    if base.strong(q.stage6/f)!=h[f]:raise ValueError('Repeat build output mismatch: '+f)
 z={'second_fresh_reduction_database':True,'exact_release_files_reproduced':len(h),'mismatches':0,
    'scope':'Exact quantitative export replay from the same complete frozen contextual annotations and patch evidence; does not claim independent human evaluation or two from-scratch model runs.',
    'identical_complete_release_sha256_by_file':h,'verified_clean_words':one['clean_preliminary_words'],'verified_denominator':one['denominator'],'verified_documents':one['documents'],
    'independent_alignment_and_arithmetic_progress_reported_separately':True}
 base.put_json(q.out,z);print(base.dump(z),flush=True)
if __name__=='__main__':main()

