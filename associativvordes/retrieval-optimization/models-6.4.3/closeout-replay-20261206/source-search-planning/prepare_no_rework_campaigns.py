"""Generate one exact next-action list; never send reviewed duplicate scopes for research."""
import argparse
import collections
import gzip
import json
from pathlib import Path
from rank_closeout_frequency import read, rows, digest
from restore_stage643_locked_projection import LOCK, canon


def run(root, owner, pack):
    rank=json.loads((root/'rank/receipt.json').read_text())
    plan=json.loads((root/'plan/plan.json').read_text())
    assert rank['inputs']['index']==plan['index_sha256']==digest(root/'index.sqlite')
    assert rank['inputs']['queue']==digest(root/'remaining.jsonl.gz')
    assert plan['work_sha256']==digest(root/'plan/work.jsonl.gz')
    assert LOCK['owner_base']==digest(owner)
    work={w['scope']:w for w in rows(root/'plan/work.jsonl.gz')}
    db=read(root/'index.sqlite'); own=read(owner)
    aliases={}
    for path in ('exact-owner-archive-aliases.jsonl.gz','protected-aliases-1.json'):
        k='ordinary_aliases' if path.endswith('.gz') else 'protected_aliases'
        assert rank['inputs'][k]==digest(pack/path)
        docs=(rows(pack/path) if path.endswith('.gz') else json.loads((pack/path).read_text())['matched_protected_aliases'])
        for a in docs:
            scope,target=(a['scope'],a['canonical_membership']) if 'scope' in a else (a['archive_scope'],a['canonical_binding'])
            assert scope not in aliases and scope in work
            w=work[scope]
            result=db.execute('''select m.family,m.language,m.lexeme_id,m.sense_id,b.model_id
                from membership m join binding b on m.id=b.membership_id where m.id=?''',(target,)).fetchone()
            expected=(w['family'],w['language'],w['lexical_identity'],w['sense'],a.get('documented_model',a.get('model')))
            assert result==expected and w['finite_comparison']=='alias_or_special'
            owner_result=own.execute('''select m.family_id,m.language,m.lexeme_id,m.sense_id,d.status
                from owner_confirmed_membership m join owner_decision d on m.decision_id=d.id where m.id=?''',(target,)).fetchone()
            assert owner_result==(*expected[:4],'eligible')
            aliases[scope]={'canonical_existing_scope':target,'kind':k}
    for live,raw in db.execute("select scope,payload from owner_model_resolution where status='reviewed_source_disagreement'"):
        conflict=json.loads(raw); duplicate=conflict['archive_membership_id']
        if duplicate not in work:continue
        dw=work[duplicate]; lw=work[live]
        assert duplicate not in aliases and dw['finite_comparison']=='alias_or_special'
        assert (dw['family'],dw['language'],dw['lexical_identity'],dw['word'])==(lw['family'],lw['language'],lw['lexical_identity'],lw['word'])
        aliases[duplicate]={'canonical_existing_scope':live,'kind':'same_active_owner_conflict'}
    assert len(aliases)==rank['counts']['exact_alias_scopes_ignored_in_competition']
    inert=set(rank['reviewed_inherited_base_non_derivative_scopes'])
    assert not inert.intersection(aliases) and inert.issubset(work)
    remaining=[w for i,w in work.items() if i not in aliases and i not in inert]
    assert len(remaining)==rank['counts']['scopes']
    action_classes=collections.Counter()
    shared=collections.defaultdict(list)
    for w in remaining:
        for loc in w['exact_article_loci']:
            shared[tuple(loc[:4])].append(w['scope'])
        action_classes['protected_review' if w['protected'] or w['blocker']=='protected_model_review' else 'ordinary_review']+=1
    old_actions=sum(w['blocker'] in ('first_formation_archive_article_bridge','first_formation_at_exact_source_locus') for w in work.values())
    same=sum(w['blocker'] in ('first_formation_archive_article_bridge','first_formation_at_exact_source_locus') for w in remaining)
    return dict(schema='stage643-next-campaigns-without-duplicate-archive-research/1',
        index_sha256=rank['inputs']['index'],raw_archive_rows=len(work),exact_approved_duplicates=len(aliases),
        previously_proven_role_rows_retained=len(inert),distinct_unresolved_scopes=len(remaining),
        ordinary_article_search_rows_before=old_actions,ordinary_article_search_rows_after=same,
        action_classes=dict(action_classes),
        shared_exact_article_requests=[{'locus':k,'scopes':sorted(set(v))} for k,v in sorted(shared.items(),key=lambda z:repr(z[0])) if len(set(v))>1],
        excluded_from_repeat_search=aliases,retained_non_derivative_roles=sorted(inert),
        active=sorted(remaining,key=lambda w:(w['protected'],-((w['finite_comparison_counts'] or {}).get('open',0)),w['scope'])),
        no_membership_or_model_changed=True,stage_completed=False)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('root','owner','pack','out'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args()
    result=run(a.root,a.owner,a.pack)
    a.out.write_bytes(gzip.compress((canon(result)+'\n').encode(),mtime=0))
    print({k:v for k,v in result.items() if not isinstance(v,(list,dict))})
