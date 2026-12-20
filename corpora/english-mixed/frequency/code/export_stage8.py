#!/usr/bin/env python3
"""Stage8: experimental release packager. Never publishes or modifies production on its own."""
import argparse,hashlib,json,shutil,zipfile
from pathlib import Path
import stage1_build as base
LISTS=('english_mixed.lemma.cleaned_ipm6.json','accepted-headwords.tsv','accepted-lemma-pos.tsv','profiles-by-genre-source.tsv.zst','subcorpus-statistics.json','stage6-receipt.json')
EXTRA_QA={
 'source_recovery':'stage2-recovery-verification.json','evidence_audit':'lexical-evidence.json','evidence_regression':'lexical-evidence-regression.json',
 'rereview_agreement':'stage7-blind-agreement.json','genre_sensitivity':'genre-sensitivity.json',
 'second_build':'stage6-reproducibility.json','frequency_review':'frequency-strata-review.json'
}
SAFE_QA=('qa/stage2-clean-manifest.json','qa/quality-gate.json','qa/production-coverage-summary.json','qa/D415-coverage-summary.json','qa/stage5-manifest.json','qa/stage3-engine-comparison.json')
def main():
    a=argparse.ArgumentParser()
    for name in ('stage2','stage3','stage5','stage6','stage7','out'):a.add_argument('--'+name,required=True,type=Path)
    a.add_argument('--index-production-summary',required=True,type=Path);a.add_argument('--index-development-summary',required=True,type=Path);a.add_argument('--experiments',type=Path)
    for k in EXTRA_QA:a.add_argument('--'+k.replace('_','-'),type=Path)
    q=a.parse_args()
    corpus=json.loads((q.stage2/'clean-manifest.json').read_text())
    stage5=json.loads((q.stage5/'stage5-manifest.json').read_text())
    stage6=json.loads((q.stage6/'stage6-receipt.json').read_text())
    stage7=json.loads((q.stage7/'mechanical-and-blind.json').read_text())
    if not stage7['agreement_of_full_absolute_counts'] or stage7['unexplained_arithmetic_differences'] or stage7['missing_records'] or stage7['independent_mechanical_replay']!='passed' or stage7['counts_and_IPM_by_subcorpus_checked']<=0:raise ValueError('mechanical release gate')
    if stage7['sha256_of_stage6']!=base.strong(q.stage6/'stage6-receipt.json') or stage6['input_stage5_manifest_sha256']!=base.strong(q.stage5/'stage5-manifest.json') or stage6['stage2_manifest_sha256']!=base.strong(q.stage2/'clean-manifest.json'):raise ValueError('wrong integral release basis')
    if stage7['blocks_checked']!=len(corpus['blocks']) or stage6['clean_preliminary_words']!=50_000_000:raise ValueError('missing cleaned corpus content')
    if any(v['shortfall'] for v in corpus['exact_quotas'].values()):raise ValueError('genre mass failed')
    gate=stage7['linguistic_holdout']
    if gate.get('preregistered_holdout_positions') or not gate.get('reviewed_contexts') or gate['expected_contexts']!=gate['reviewed_contexts'] or gate.get('missing_contexts'):raise ValueError('the preselected blind sample must be reviewed')
    # Never infer the project's numerical acceptance from a model rater or a treebank of a different distribution.
    proof=gate.get('human_validation',False)
    numeric=gate.get('human_target_passes_with_confidence_bound',False)
    verdict='accepted' if proof and numeric else 'experimental_linguistic_quality_not_certified'
    out=q.out.resolve();out.mkdir(exist_ok=True,parents=True);qa=out/'qa';qa.mkdir(exist_ok=True)
    for n in LISTS:
        f=q.stage6/n
        if n!='stage6-receipt.json' and stage6['artifact_sha256'][n]!=base.strong(f):raise ValueError('release file changed: '+n)
        shutil.copyfile(f,out/n)
    shutil.copyfile(q.stage2/'clean-manifest.json',qa/'stage2-clean-manifest.json')
    shutil.copyfile(q.stage5/'stage5-manifest.json',qa/'stage5-manifest.json')
    for f,n in [(q.index_production_summary,'production-coverage-summary.json'),(q.index_development_summary,'D415-coverage-summary.json')]:
        v=json.loads(f.read_text());allow={'source_kind','counts','observed','structural_limits','stage6_basis','benchmarking','scope','status_counts','indexes','sources','corpora_overlap'}
        # A caller supplies public metadata only, never per-record coordinates or lemmas.
        if len(f.read_bytes())>250_000 or any(k.lower() in ('texts','examples','rows','source_items') for k in v):raise ValueError('expected indexed metadata only')
        shutil.copyfile(f,qa/n)
    base.put_json(qa/'quality-gate.json',dict(stage7,release_status=verdict))
    if q.experiments:shutil.copyfile(q.experiments,qa/'stage3-engine-comparison.json')
    def safe(d):
        if isinstance(d,dict):
            return all(k.lower() not in {'text','surface','lemma','filename_private','doc_id','rows','examples','private-locator'} and safe(v) for k,v in d.items())
        if isinstance(d,list):return all(map(safe,d))
        return isinstance(d,(str,int,bool,float)) or d is None
    extras=[]
    for arg,name in EXTRA_QA.items():
        p=getattr(q,arg)
        if p is None:continue
        model=json.loads(p.read_bytes())
        if p.stat().st_size>100_000 or not safe(model):raise ValueError('Supplementary QA must be privacy-safe aggregate JSON: '+arg)
        if arg=='second_build' and (not model.get('second_fresh_reduction_database') or model.get('mismatches')!=0 or not model.get('identical_complete_release_sha256_by_file')):
            raise ValueError('Confirmed exact reproduction required for this report')
        shutil.copyfile(p,qa/name);extras.append('qa/'+name)
    hashes={}
    for f in sorted([*(out/n for n in LISTS),*(out/n for n in (*SAFE_QA,*extras) if (out/n).exists())]):
        hashes[str(f.relative_to(out))]=base.strong(f)
    r={'stage':8,'release_scope':'experimental English mixed category, not production and not integrated into the associative index',
       'linguistic_gate':verdict,'stage3_version_lock_sha256':base.strong(q.stage3/'models-lock.json'),'input_source_corpus_sha256':'c989d1ad9c5689260e18006d422cb602a432804ca36b52d91d54e9d504f2350a',
       'mechanical_gate':True,'exact_genre_quotas':{g:d['word_count'] for g,d in corpus['exact_quotas'].items()},'files_sha256':hashes,
       'annotated_documents':stage6['documents'],'clean_preliminary_words':stage6['clean_preliminary_words'],'denominator':stage6['denominator'],'confirmed_occurrences':stage6['confirmed_numerator'],
       'accepted_lemmas':stage6['accepted_headwords'],'singleton_lemmas':stage6['confirmed_singletons'],'lemma_pos_pairs':stage6['lemma_pos_pairs'],'prototype_changes_production':False}
    base.put_json(out/'release-receipt.json',r)
    pp=out/'SHA256SUMS';pp.write_text(''.join(f'{h}  {n}\n' for n,h in sorted(hashes.items()))+f'{base.strong(out/"release-receipt.json")}  release-receipt.json\n')
    arc=out/'Interal_EN_Mixed_English_Frequencies.zip';tmp=arc.with_suffix('.part');stamp=(2026,12,20,0,0,0)
    with zipfile.ZipFile(tmp,'w') as z:
        for n in [*hashes,'release-receipt.json','SHA256SUMS']:
            info=zipfile.ZipInfo(n,stamp);info.compress_type=zipfile.ZIP_STORED if n.endswith('.zst') else zipfile.ZIP_DEFLATED;info.external_attr=0o644<<16
            with (out/n).open('rb') as src,z.open(info,'w') as dst:shutil.copyfileobj(src,dst)
    with zipfile.ZipFile(tmp) as z:
        if z.testzip() is not None:raise ValueError('zip invalid')
    tmp.replace(arc)
    base.put_json(out/'release-zip-check.json',{'name':arc.name,'sha256':base.strong(arc),'bytes':arc.stat().st_size})
    print(base.dump({k:v for k,v in r.items() if k not in ('files_sha256','exact_genre_quotas')}),flush=True)
if __name__=='__main__':main()

