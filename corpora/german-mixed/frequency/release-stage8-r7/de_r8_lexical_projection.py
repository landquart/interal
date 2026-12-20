#!/usr/bin/env python3
"""Read the pinned verified German baseline and verified exact sparse correction authority."""
import argparse,hashlib,json,pathlib,runpy

BASE='02fb5ac7cb7155ae7a8f43aadccf491211683b7fa6f26aecdf3fc1e15964d49c'
R7_UPGRADER='3f9d4fb01f9845e6dfef4364ecffc58896a915375ec62d868e559557d57aca90'
BASE_CACHE='a6e061925d2a58d9140934596283c37a212f5339573933d439f3e2c1ef00ba12'
BASE_CACHE_STREAM='2b203a66aab2eae906f0047b316b2b1ea3cf9f9e9c6c189427857d0d19d2737f'
BASE_CACHE_READER='882e64e1189716d8d1a5d980ef0f1c16158be9f7135b2f10c8855197d15a24c0'
N=46159444
HERE=pathlib.Path(__file__).parent

def need(ok,message):
 if not ok: raise ValueError(message)

def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def inspect_lineage(expected,r,R7,delta,declared_delta_sha):
 need(r['artifact_sha256']==expected and r['observed_N']==R7['observed_N']==delta['baseline_N']==N,'different corrected archive or denominator')
 need(r['ready_blocks']==R7['ready_blocks']==478 and r['observed_documents']==R7['observed_documents']==540094,'incomplete freeze')
 need(r['ready_snapshot_sha256']==R7['ready_snapshot_sha256'] and r['input_manifest_sha256']==R7['input_manifest_sha256'],'different corpus')
 need(R7['complete_R7_mechanically'] is True and R7['all_S5_vs_independent_S4_exact_scoped_counts_equal'] is True,'bad baseline verification')
 need(delta['baseline_archive_sha256']==r['base_archive_sha256']==R7['artifact_sha256']==BASE,'base lineage mismatch')
 need(r['address_delta_sha256']==declared_delta_sha and r['patch_lineage_sha256_fields']['patch_receipt_sha256']==delta['patch_receipt_sha256'],'correction lineage mismatch')
 need(r['R8_exact_confirmed_address_delta_independent_replay_verified'] is True and
      r['all_S5_vs_independent_S4_exact_scoped_counts_equal'] is False and
      r['pinned_R7_baseline_all_S5_vs_independent_S4_exact_scoped_counts_equal'] is True,'require corrected independent replay, not uncorrected Stage4 equality')
 need(r['delta_N']==delta['N_delta']==0 and r['delta_UD']==delta['UD_delta']==r['delta_punct_sym']==delta['punct_sym_delta'],'token denominator mismatch')
 need(sum(a[-1] for a in delta['rows'])==0 and delta['only_exact_context_changes'] and delta['verified_raw_bytes_unmodified'],'not exact confirmed sparse correction')

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for flag in ('baseline-receipt','archive','receipt','delta','reference-dir','morphynet','native-cache','native-meta','out'):
  p.add_argument('--'+flag,type=pathlib.Path,required=True)
 for flag in ('archive-sha256','receipt-sha256','delta-sha256','native-meta-sha256'):
  p.add_argument('--'+flag,required=True)
 p.add_argument('--private-pinned-base-witness-cache',type=pathlib.Path)
 a=p.parse_args()
 need(sha(a.receipt)==a.receipt_sha256 and sha(a.delta)==a.delta_sha256 and sha(a.native_meta)==a.native_meta_sha256,'declared SHA256 mismatch')
 need(sha(HERE/'de_r7_lexical_projection_experiment_v3.py')==R7_UPGRADER,'native reference code drift')
 R=json.loads(a.baseline_receipt.read_bytes()); rr=json.loads(a.receipt.read_bytes()); d=json.loads(a.delta.read_bytes())
 need(rr['base_archive_receipt_sha256']==sha(a.baseline_receipt),'baseline receipt mismatch')
 def checker(r,h):
  need(rr==r and h==a.archive_sha256,'different archive verified in projection')
  inspect_lineage(h,r,R,d,a.delta_sha256)
 checker(rr,sha(a.archive))
 n=json.loads(a.native_meta.read_bytes()); m=runpy.run_path(str(HERE/'de_r8_projection_engine.py')); v=runpy.run_path(str(HERE/'de_r7_lexical_projection_experiment_v3.py'))
 if a.private_pinned_base_witness_cache is not None:
  q=HERE/'de_r7_freeze_base_witness_cache.py'
  need(sha(q)==BASE_CACHE_READER and sha(a.private_pinned_base_witness_cache)==BASE_CACHE,'base lexical cache drift')
  evidence=m['Evidence'](); c=runpy.run_path(str(q))
  need(c['consume'](evidence,a.private_pinned_base_witness_cache,BASE_CACHE_STREAM,m)==290720,'truncated base lexical cache')
 else: evidence=m['prepared'](a.reference_dir,a.morphynet)
 n0=len(evidence.types)
 k=v['native'](evidence,a.native_cache,n['compiled_cache_sha256'],n); need(len(evidence.types)>n0,'native lexical references missing')
 result=m['inspect'](evidence,a.archive,a.receipt,a.out,checker)
 result.update(schema='interal-de-addressed-r8-public-projection-v1',private_archive_sha256=a.archive_sha256,private_archive_receipt_sha256=a.receipt_sha256,
               patched_addresses=d['counted_repaired_occurrences'],verified_raw_unchanged=True,canonical_overlay_sha256=a.delta_sha256,
               independent_lexical_attestation_native_rows=k,reference_does_not_change_frequencies=True)
 print(m['jc'](result).decode(),end='')
if __name__=='__main__':main()
