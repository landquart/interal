"""Audit current Stage 6.4.3 bounds and unresolved criteria without approving them."""
import argparse
from collections import Counter, defaultdict
from pathlib import Path
import gzip
import json

from restore_stage643_locked_projection import require, ro, sha


def read(path):
    return json.loads(gzip.decompress(path.read_bytes()) if path.suffix=='.gz' else path.read_bytes())


def exact_owner_reviews(db, packet):
    lock='71023b6ea87fccc79ece143b042411f58de38470ab9911c3ee30d0dec8115e89'
    require(sha(packet)==lock,'exact owner proposal packet drift')
    with gzip.open(packet,'rt') as f:
        reviews={row['id']:row for row in map(json.loads,f)}
    require(len(reviews)==39,'wrong original review scope count')
    current={x:(state,json.loads(payload)) for x,state,payload in
             db.execute('select scope,status,payload from owner_model_resolution')}
    require(set(reviews)==set(current),'reviewed owner scope lost or duplicated')
    for ident,row in reviews.items():
        state,saved=current[ident]
        require(saved==row and state==row['review_status'],'reviewed owner payload drift')
        if state=='reviewed_source_disagreement':
            require(row['word']=='héritage' and len(row['alternative_models'])==2 and
                    not db.execute('select 1 from binding where membership_id=?',(ident,)).fetchall(),
                    'conflict has been silently bound')
            continue
        target=row['alias_target'] or ident
        actual=db.execute("""select m.lexeme_id,m.sense_id,m.family,m.language,b.model_id
                          from membership m join binding b on m.id=b.membership_id
                          where m.id=?""",(target,)).fetchall()
        require(actual==[tuple(row[k] for k in ('lexeme','sense','family','language','documented_model'))],
                'documented protected model or alias target drift')
        if row['alias_target']:
            require(not db.execute('select 1 from binding where membership_id=?',(ident,)).fetchall(),
                    'known alias has been bound twice')
    return {'packet_sha256':lock,'exact_scopes':len(reviews),
            'outcomes':dict(Counter(state for state,_ in current.values()))}


def execute(root, queue, priority, caps):
    index=root/'index.sqlite'
    digest=sha(index)
    rank=read(root/'rank/receipt.json')
    plan=read(root/'plan/plan.json')
    require(digest==rank['inputs']['index']==plan['index_sha256']==queue['index_sha256']==
            priority['checkpoint_index_sha256']==caps['input_index_sha256'],'acceptance input generation mismatch')
    model_audit=root/'rank/model-audit.jsonl.gz'
    require(sha(model_audit)==rank['output_sha256']['model-audit.jsonl.gz'],'model audit did not match rank')
    counts=rank['counts']
    c=defaultdict(list)
    with gzip.open(model_audit,'rt') as f:
        for x in map(json.loads,f):
            if x['finite_top_five']:
                c[x['family'],x['language']].append(x)
    ambiguous=sum(any(x['finite_top_five']['certain_in_finite_top5']!=x['finite_top_five']['possible_top5']
                      for x in models) for models in c.values())
    A_assigned=sum(x['A']!=[0,100] for models in c.values() for x in models)
    with ro(index) as db:
        owner_review=exact_owner_reviews(db,Path(__file__).resolve().parents[2]/'owner-model-review.jsonl.gz')
        state_src=defaultdict(dict)
        for l,s,state,n in db.execute('select language,source_id,state,count(*) from ipm_lexeme_source group by 1,2,3'):
            state_src[l].setdefault(s,{})[state]=n
        t=['binding','model','membership','ipm_source','residual','restored_binding_provenance']
        sizes={t:db.execute(f'select count(*) from {t}').fetchone()[0] for t in t}
        risk={'source_points':0,'contextual_lower_bounds':0,'bounded_intervals':0,'unknown_uppers':0}
        for per_lang in state_src.values():
            for datum in per_lang.values():
                for label,state in [('source_points','verified_point'),('contextual_lower_bounds','verified_exact_contextual_lexical_floor'),
                                    ('bounded_intervals','bounded_interval'),('unknown_uppers','unknown_upper')]:
                    risk[label]+=datum.get(state,0)
        require(db.execute('pragma integrity_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),
                'catalogue integrity not verified')
    require(counts['globally_certified']==0 and caps['visible_changes_before_after']['globally_certified']==[0,0],
            'acceptance report cannot consume unmatched global certification')
    return {'schema':'stage643-current-verified-open-gates/1','checkpoint_index_sha256':digest,
        'stage_completed':False,'counts':sizes,'initial_39_proposals':owner_review,'frequency_source_totals_by_language':state_src,'frequency_rollup':risk,
        'ordinary_archived_active_scopes':queue['action_classes']['ordinary_review'],
        'protected_or_conflict_archived_active_scopes':queue['action_classes']['protected_review'],
        'active_archived_scopes_with_specific_next_evidence':priority['prior_research_reused'],
        'ranks':{'admitted_only':counts['admitted_finite_winners'],
                 'captured_under_separate_exact_literal_caps':caps['visible_changes_before_after']['captured_finite_winners'][1],
                 'full_scope_certified':0,
                 'internal_open_comparisons_not_added_to_external_lanes':counts['open_comparisons']},
        'top_five':{'family_language_cases_with_a_finite_comparison':len(c),
                    'not_a_unique_top_five_even_within_finite_comparison':ambiguous,
                    'models_with_paired_A_evidence_in_comparison':A_assigned},
        'gates_remaining':['catalogue horizon or exhausted source-specific proof for all remaining cases',
                           'extent and impact of incomplete original corpus information',
                           'proven unique top five or verified documented uncertainty under approved bounds',
                           'independent final validation and published acceptance']}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('root','queue','priority','caps','out'):
        p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args()
    o=execute(a.root,read(a.queue),read(a.priority),read(a.caps))
    a.out.write_text(json.dumps(o,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
