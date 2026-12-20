#!/usr/bin/env python3
"""Exercise the actual reducer and independent verifier with a small, reindexed real subset."""
import argparse,collections,hashlib,json,tempfile
from pathlib import Path
import stage1_build as s
import reduce_stage6 as rr
import verify_stage7 as vv

def main():
 a=argparse.ArgumentParser()
 for k in ('checkpoint','lexicon','work','report'):a.add_argument('--'+k,type=Path,required=True)
 x=a.parse_args();d=x.checkpoint
 y=Path(tempfile.mkdtemp(prefix='stage5-7-regression-',dir=x.work));c,u,p,k,out,j,bl=(y/n for n in ('stage2','stage4','stage5','counts','stage6','stage7','blind'))
 for q in (c,u,p,k,out,j,bl):q.mkdir()
 m=json.loads((d/'inputs/clean-manifest.json').read_text());lock=json.loads((d/'patches/stage5-lock.json').read_text())
 inputs=[];sha={};totals=collections.Counter();rules=collections.Counter()
 for z in [a for a in m['blocks'] if (d/'patches'/f"st5-{a['block']:04d}.json").exists()][:4]:
  n=z['block'];i=len(inputs)+1;tag=f'annotations-{n:04d}'; b=json.loads((d/'patches'/f'st5-{n:04d}.json').read_bytes());b['block']=i
  s.put_json(p/f'st5-{i:04d}.json',b)
  (c/z['filename']).symlink_to(d/'inputs'/z['filename'])
  (u/f'annotations-{i:04d}.jsonl.zst').symlink_to(d/'annotations'/(tag+'.jsonl.zst'))
  (p/b['patch']['filename']).symlink_to(d/'patches'/b['patch']['filename'])
  (k/b['counts']['filename']).symlink_to(d/'counts'/b['counts']['filename'])
  sha[i]={'counts':b['counts']['sha256'],'patch':b['patch']['sha256'],'annotation':b['stage4_sha256']}
  totals.update(b['post_totals']);rules.update(b['count_changes_by_context_rule'])
  inputs.append(dict(z,block=i))
 if len(inputs)!=4:raise ValueError('not enough real sealed blocks')
 s.put_json(c/'clean-manifest.json',{'blocks':inputs,'status':'real-subset-mechanical-check'})
 s.put_json(p/'stage5-manifest.json',{'blocks':len(inputs),'inputs':lock,'signature':lock['signature'],'blocks_sha256':sha,'totals':totals,'context_patch_counts':rules})
 s.put_json(bl/'positions-private.json',{})
 s.put_json(bl/'selection-lock.json',{'quotas':{},'source_manifest_sha256':s.strong(c/'clean-manifest.json'),'positions_signature':s.strong(bl/'positions-private.json')})
 words=sum(z['preliminary_words'] for z in inputs)
 rr.sqlite_result(out,k,p,c/'clean-manifest.json',y/'count.sqlite',expected_words=words)
 vv.run(None,c,u,p,out,bl,x.lexicon,None,j,3)
 final=json.loads((j/'mechanical-and-blind.json').read_bytes());f=json.loads((out/'stage6-receipt.json').read_bytes())
 if final['missing_records'] or final['unexplained_arithmetic_differences'] or not final['counts_and_IPM_by_subcorpus_checked']:raise ValueError('real subset regression')
 report={f0:final[f0] for f0 in ('blocks_checked','documents','valid_ids','denominator','lemma_pos_pairs','headwords','recomputed_patches','counts_and_IPM_by_subcorpus_checked','profile_rows_checked','missing_records','unexplained_arithmetic_differences')}
 report.update(real_preliminary_words=words,confirmed_numerator=f['confirmed_numerator'],status='passed real subset mechanics, not quality acceptance',scope='No stage-7 holdout was read')
 s.put_json(x.report,report);print(s.dump(report),flush=True)
if __name__=='__main__':main()

