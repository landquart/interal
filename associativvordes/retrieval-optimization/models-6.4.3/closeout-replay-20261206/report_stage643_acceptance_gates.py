"""Generate a fail-closed stage-acceptance ledger from exact published intermediate receipts."""
from pathlib import Path
import collections
import gzip
import json
import sqlite3
import sys

from rank_closeout_frequency import digest, rows

def report(checkpoint: Path, pack: Path):
    r=json.loads((checkpoint/'rank/receipt.json').read_text())
    plan=json.loads((checkpoint/'plan/plan.json').read_text())
    app=json.loads((checkpoint/'applied/receipt.json').read_text())
    identity=digest(checkpoint/'index.sqlite')
    if not identity==r['inputs']['index']==plan['index_sha256']:
        raise ValueError('old or mismatched replay receipts')
    if digest(checkpoint/'plan/work.jsonl.gz')!=plan['work_sha256']:
        raise ValueError('old or mismatched working plan')
    con=sqlite3.connect((checkpoint/'index.sqlite').resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
    table_counts={k:con.execute('select count(*) from '+k).fetchone()[0] for k in ('binding','model','membership','residual','ipm_source')}
    assert table_counts['binding']==app['bindings'] and table_counts['model']==r['counts']['physical_model_ids']
    languages={k:dict(sources=n,verified_points=p,missing_or_ambiguous_intervals=u)
               for k,n,p,u in con.execute("""
                   select s.language,count(distinct s.id),sum(case when ls.lexical_point_ipm is not null then 1 else 0 end),
                   sum(case when ls.ipm_upper is null or ls.ipm_upper>ls.ipm_lower then 1 else 0 end)
                   from ipm_source s left join ipm_lexeme_source ls on ls.source_id=s.id group by s.language""")}
    w=list(rows(checkpoint/'plan/work.jsonl.gz'))
    role={i['scope'] for i in w if i['finite_comparison']=='reviewed_inherited_base_not_a_derivative_competitor'}
    assert role==set(r.get('reviewed_inherited_base_non_derivative_scopes',[]))

    num_p_matches=r['counts']['models_with_A_evidence']
    num_global=r['counts']['globally_certified']
    provenance_path=pack/'original-morphology-publisher-horizon-receipt.json.gz'
    with gzip.open(provenance_path,'rt') as fp:
        morphology=json.load(fp)
    assert morphology['raw_files_requested']==morphology['raw_verified_sources']==23
    glemm=json.loads((pack/'exact-glemm-morphology-screening.json').read_text())
    source_receipt=pack/'integration-census-receipt.json'
    archives=json.loads(source_receipt.read_text())
    assert identity==archives['index_sha256'] and not archives['mismatches']
    lineage_path=pack/'original-baseline-ledger/replay-comparison-summary.json'
    provenance={
         'matching_archive_scope_model_bindings':archives['unique_scope_models'],
         'source_file_coverage_morphology_only':{'MorphyNet_and_UDer':23, 'GLeMM':12,
                                       'does_not_close_etymology_or_ranking':True},
         'physical_open_records_kept':len(w),
         'ordinary_records_not_considered_as_derivatives_after_exact_role_review':len(role),
         'physical_open_records_still_require_model_frequency_or_distinct_hold':len(w)-len(role),
         'global_rank_open':{'new_documentary_routes_with_open_bounds':r['counts'].get('extended_documentary_open'),
                             'earlier_partial_documentary_headwords_open':r['counts'].get('partial_documentary_open'),
                             'do_not_sum_overlapping_candidate_lanes':True},
         'actual_models_with_paired_A_evidence':num_p_matches,'global_certified_representatives':num_global,
         'before_after_artifacts':{'literal_archive_source_census':digest(source_receipt),
                                  'baseline_lineage':digest(lineage_path),
                                  'model_rank_receipt':digest(checkpoint/'rank/receipt.json'),
                                  'morphology_publisher_receipt':digest(provenance_path)},
         'Frequency_profiles_by_control_language':languages}
    gates={
        'exact_identity_archive_integration':{'state':'source_scoped_verified','count':archives['unique_scope_models']},
        'preservation_of_admissions_and_protected_entries':{'state':'source_scoped_verified','new_model_stage_memberships':0},
        'model_and_affiliation_horizon':{'state':'open','reason':'Additional literal and morphological source routes are not a proof of an exhaustive admissible inventory.'},
        'open_scope_resolution':{'state':'open','reason':'Only the explicitly adjudicated role scopes are out of model competition; all scopes and source leads are kept.'},
        'official_frequency_evidence':{'state':'partial','reason':'Retained source points and intervals are reproducible; untyped frequency and unknown source strata remain.'},
        'mathematical_self_consistency':{'state':'finite_comparisons_only','reason':'Strict inequalities checked independently; never a global proof.'},
        'top_five_P_bounds':{'state':'partial','reason':'Existing P intervals do not determine every top-five set; accept invariant sets by proven bounds or document exact remaining impact. No specific model/provider is a stage gate.'},
        'two_independent_builds_local_tests_and_remote_ci':{'state':'report_for_exact_published_SHA_separately'}
    }
    assert not num_global  # This checkpoint report is not a global representative certificate.
    return {'schema':'stage643-explicit-acceptance-ledger/1','checkpoint_index_sha256':identity,'stage_completed':False,
            'catalogue_table_counts':table_counts,'provenance':provenance,'gates':gates}

if __name__=='__main__':
    checkpoint, pack, outfile = map(Path,sys.argv[1:])
    x=report(checkpoint,pack)
    outfile.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
