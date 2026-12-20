#!/usr/bin/env python3
"""Package already verified experimental R3; raw annotations/contexts cannot enter the allowlist."""
import argparse, csv, hashlib, io, json, shutil, zipfile
from pathlib import Path
from materialize_r3_profiles import dig

FILES=('english_mixed.lemma.cleaned_ipm6.json','accepted-headwords.tsv','accepted-lemma-pos.tsv','subcorpus-statistics.json')
CHECKS=('R3_FINAL_APPLICATION.json','R3_INDEPENDENT_VERIFICATION.json','R3_ACCEPTANCE_COVERAGE.json','R3_DEVELOPMENT_SUMMARY.json','R3_CASE_DECISIONS.json','R3_PROFILE_DELTA_REPLAY.json','README_RU.md','SOURCES.json')
TOOLS=('replay_r3_candidate.py','verify_r3_independent.py','test_r3_occurrence_invariants.py','materialize_r3_profiles.py','extract_r3_residual.py','package_r3_candidate.py')
ARCHIVE='Interal_EN_Mixed_English_Frequencies_R3_EXPERIMENTAL.zip'
def read(p):return json.loads(p.read_bytes())
def put(p,x):
 with p.open('x') as q:q.write(json.dumps(x,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
def pack(q):
 work=q.work; out=q.out; root=work/'candidate-r3-final'; fv=root/'experiment-frequencies'; vv=work/'candidate-validated'
 original=read(root/'R3_EXACT_APPLICATION_RECEIPT.json'); app={k:v for k,v in original.items() if k!='checks_by_changed_block'}
 assert app['all_R3_exact_occurrence_operations']==183 and app['new_acceptance_data_accessed']==False
 proof=read(vv/'R3_INDEPENDENT_VERIFICATION.json'); r3=proof['R3_counts']; assert r3['denominator']==50_335_498 and r3['documents']==111578
 assert dig(fv/FILES[0])==proof['R3_rank_sha256']
 lvl=read(q.acceptance/'sealed-draw'/'LOCK.json')
 assert lvl['candidate_predictions_accessed']==lvl['gold_votes_accessed']==False and lvl['thresholds']=={'lemma':.99,'upos':.98}
 covered=[]
 for r in lvl['sampling']:
  safe={k:v for k,v in r.items() if k!='subgroup'}
  if r['genre']!='fiction':safe['provider_or_stratum']=r['subgroup']
  else:safe['provider_or_stratum']='protected fiction document '+str(1+sum(d['genre']=='fiction' for d in covered))
  covered.append(safe)
 ref={'sealed_selection_sha256':dig(q.acceptance/'sealed-draw'/'LOCK.json'),
      'preliminary_opportunities':lvl['preliminary_opportunities'],'documents':lvl['unique_documents'],'genre_sizes':covered,'speech_missing_planned_positions':lvl['blocked_genre_planned_quotas']['speech'],
      'current_thresholds':lvl['thresholds'],'fixed_source_overlap_checks':{'confirmed_R3_addresses_not_in_fresh_selection':183,'prohibited_document_id_overlaps':0,'prohibited_clean_hash_overlaps':0,'prohibited_original_hash_overlaps':0},
      'private_selection_and_predictions_not_joined':True,'fresh_review_scores':None,'full_corpus_acceptance_available_under_frozen_design':False,
      'structural_limits':'Speech has no fresh opportunities after talker and sitting/session separation in this frozen design; the eight fiction books are not representative of the 5M fiction words; Switchboard cluster support is thin; acceptance therefore not inferred.',
      'scope':'Descriptive covered cohort only if subsequently reviewed. No human/model ratings have been collected for this candidate on this frame. No reroll and no production acceptance.'}
 l=read(q.lexical/'aggregate-receipt.json'); result=read(q.lexical/'score-private.json')
 proof0=read(q.lexical/'exact-address-votes-receipt.json')
 dev={'dictionary_witness':{'candidate_occurrences':l['candidates'],'distinct_candidate_types':l['candidate_types'],'eligible_reference_proportion_ceiling_pp':l['max_gain_pp_relative_total_if_only_these_exact_addresses'],
   'dual_reviewed_development_contexts':result['double_reviewed'],'exact_lemma_repairs_confirmed':proof0['same_pos_address_count'],'exact_lemma_plus_pos_repairs_confirmed':proof0['joint_pos_repair_address_count'],
   'guard_results_aggregate':result['double'],'broad_rule_admitted':False,'review_receipt_sha256':dig(q.lexical/'exact-address-votes-receipt.json')},
   'contextual_UPOS':{'independent':read(q.pos/'independent-score.json')['results'],'intersection':read(q.pos/'conservative-agreement-score.json')['results'],
    'generalization':{'for':'39/42 independently supported, below 95% guard and three abstentions; 32 exact two-reviewer supports only','or_else':'11/11 supported but fewer than 24; 11 exact only'},
    'broad_rule_admitted':False,'blind_selection_sha256':dig(q.pos/'selection-lock.json')},
   'alternative_engine_consensus':{'comparison':'Official external UD EWT fit; disjoint GUM external development 8961 fixed tokens, not corpus acceptance',
    'Stanza_fast_lemma_correct':8863,'guarded_stanza_plus_spacy_udpipe_lemma_correct':8842,'lemma_gains':1,'lemma_regressions':22,'UPOS_before_after_correct':[8722,8722],'admitted':False,'report_sha256':dig(q.alt/'result.json')}}
 out.mkdir(exist_ok=False,parents=True); public=out/'repo';public.mkdir();zwork=out/'archive-input';zwork.mkdir()
 for k,a in [('R3_FINAL_APPLICATION.json',app),('R3_ACCEPTANCE_COVERAGE.json',ref),('R3_DEVELOPMENT_SUMMARY.json',dev),('R3_PROFILE_DELTA_REPLAY.json',read(work/'R3_PROFILE_DELTA_REPLAY.json')),('SOURCES.json',read(work/'R3_SOURCES.json'))]:
  put(public/k,a)
 for f,d in [('R3_CASE_DECISIONS.json',root/'R3_CASE_DECISIONS_PUBLIC.json'),('R3_INDEPENDENT_VERIFICATION.json',vv/'R3_INDEPENDENT_VERIFICATION.json')]:
  shutil.copyfile(d,public/f)
 for n in TOOLS:shutil.copyfile(work/n,public/n)
 for n in ('delta-lemma-pos-ipm.tsv','delta-profile-counts.tsv'):shutil.copyfile(vv/n,public/n)
 body=(work/'RESULTS_TEMPLATE_RU.md').read_text()
 fields=dict(lemmas=r3['accepted_headwords'],pairs=r3['lemma_pos_pairs'],numerator=r3['confirmed_numerator'],blocks=app['blocks_replayed_from_canonical_annotation'],
  delta_lemmas=r3['accepted_headwords']-proof['R2_counts']['accepted_headwords'],delta_num=r3['confirmed_numerator']-proof['R2_counts']['confirmed_numerator'],
  both_checks=proof['published_profiles_independently_recomputed_line_by_line']['R3'],r3_sha=proof['R3_rank_sha256'],
  changed_d415=proof['index_D415_comparison']['comparison']['compatible_count_changed'],
  public_profile_sha=read(work/'R3_PROFILE_DELTA_REPLAY.json')['R3_profile_sha256'])
 for k,v in fields.items():body=body.replace('@'+k+'@',format(v,',').replace(',',' ') if isinstance(v,int) else str(v))
 assert '@' not in body;(public/'README_RU.md').write_text(body)
 for n in FILES:shutil.copyfile(fv/n,zwork/n)
 for n in [*CHECKS,'delta-lemma-pos-ipm.tsv','delta-profile-counts.tsv','materialize_r3_profiles.py']:
  shutil.copyfile(public/n,zwork/n)
 ss=zwork/'SHA256SUMS';ss.write_text(''.join(f'{dig(p)}  {p.name}\n' for p in sorted(zwork.iterdir()) if p.is_file()))
 zp=out/ARCHIVE
 with zipfile.ZipFile(zp,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9,allowZip64=False) as z:
  for a in sorted(zwork.iterdir()):
   zi=zipfile.ZipInfo(a.name,(2026,12,20,0,0,0)); zi.compress_type=zipfile.ZIP_DEFLATED;zi.external_attr=0o644<<16
   z.writestr(zi,a.read_bytes(),compresslevel=9)
 with zipfile.ZipFile(zp) as z:
  assert z.testzip() is None and set(z.namelist())=={x.name for x in zwork.iterdir()}
  assert all(hashlib.sha256(z.read(p.name)).hexdigest()==dig(p) for p in zwork.iterdir())
 parts=public/'parts';parts.mkdir()
 parent_h=dig(zp);summ=[]
 with zp.open('rb') as f:
  for i,data in enumerate(iter(lambda:f.read(110_000),b''),1):
   n=parts/f'part-{i:02d}.bin';n.write_bytes(data);summ.append({'path':'parts/'+n.name,'sha256':dig(n),'bytes':len(data)})
 h=hashlib.sha256()
 for d in summ:h.update((public/d['path']).read_bytes())
 assert h.hexdigest()==parent_h and sum(t['bytes'] for t in summ)==zp.stat().st_size
 rt={'artifact_name':ARCHIVE,'artifact_bytes':zp.stat().st_size,'artifact_sha256':parent_h,'parts_in_exact_order':summ,'independent_stage7_acceptance':False,
     'readable_zip_entries':len(list(zwork.iterdir())),'entries_checked_by_sha256':True, 'R3_rank_sha256':proof['R3_rank_sha256'],
     'profile_reconstruction_verification_sha256':dig(work/'R3_PROFILE_DELTA_REPLAY.json'),'raw_source_or_positional_data_in_archive':False}
 put(public/'manifest.json',rt)
 print(json.dumps({k:v for k,v in rt.items() if k!='parts_in_exact_order'}|{'part_count':len(summ)},ensure_ascii=False))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('work','acceptance','lexical','pos','alt','out'):p.add_argument('--'+n,type=Path,required=True)
 pack(p.parse_args())
