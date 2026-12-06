"""Join every residual scope to exact retained provenance and current rank bounds.
A reference match is a retrieval locator, not evidence that the route is proved.
"""
import collections,gzip,json,sys
from pathlib import Path
from automatic_frequency import canon,digest,dbread
from rank_closeout_frequency import rows,dump
FINAL='a30d438c8be92559da8ca79dfee143c9cc0f3b0074d2223fb1079d52bfef53f9'
def run(current,final,rank,pack,out):
    index=final/'index.sqlite';assert digest(index)==FINAL
    active=json.load(gzip.open(current/'active.json.gz','rt'))['active']; assert len(active)==86
    priority=json.loads((current/'priority.json').read_text());routes={s:r for r in priority['next_evidence_routes'] for s in r['scopes']}
    p=pack/'protected-enderru-review.json.gz'; protected={r['scope']:r for r in json.load(gzip.open(p,'rt'))['scopes']}
    rankrows=list(rows(rank/'model-audit.jsonl.gz')); impacts={r['scope']:r for r in rows(rank/'pending-ranking-impact.jsonl.gz')}
    by=collections.defaultdict(list);look=collections.defaultdict(list);need={r['scope'] for r in active}
    for r in rankrows:
        for s,hi,dom in r['residual']:by[s].append({'model':r['model'],'incumbent_F_lower':r['finite_F'][0],'scope_F_upper':hi,'strictly_dominated':dom})
    # Only specific historical/protection evidence, not repetitious rank receipts.
    candidates=[*pack.glob('*base-role.jsonl.gz'),*pack.glob('*protected*review*.json.gz'),*pack.glob('*protected*source*.json.gz'),*pack.glob('*sensitivity*.json.gz'),*pack.glob('*heritage*.json')]
    candidates+= [x for x in (pack/'source-search-planning').iterdir() if x.is_file() and any(t in x.name for t in ('hold','documentary-review','exact-review','conditional','role-review')) and x.suffix in ('.json','.gz')]
    for path in sorted(set(candidates)):
        try:text=gzip.open(path,'rt').read() if path.suffix=='.gz' else path.read_text()
        except (OSError,UnicodeError):continue
        hits=[s for s in need if '"'+s+'"' in text]
        if hits:
            info={'path':str(path.relative_to(pack)),'sha256':digest(path),'grade':'exact_identifier_retrieval_locator_not_new_certificate'}
            for s in hits:look[s].append(info)
    db=dbread(index);result=[]
    for r in active:
        s=r['scope']; le=r['lexical_identity'];lo,hi,pay=db.execute('select F_lower,F_upper,payload from ipm_lexeme where id=?',(le,)).fetchone();v=json.loads(pay)
        ipm={i:{'lower':a,'upper':b,'state':st,'point':pt} for i,a,b,st,pt in db.execute('select source_id,ipm_lower,ipm_upper,state,lexical_point_ipm from ipm_lexeme_source where lexeme_id=? order by source_id',(le,))}
        cmp=by[s];assert sum(x['strictly_dominated'] for x in cmp)==impacts[s]['bounded'] and sum(not x['strictly_dominated'] for x in cmp)==impacts[s]['open']
        route=routes.get(s);pr=protected.get(s) if r['protected'] else None
        if r['protected']:
            assert pr and pr['scope']==s; nextstep='Retain exact prior protection; adjudicate only within its family/sense scope; see recorded alternatives or exclusion.'
        elif r['blocker']=='protected_model_review':nextstep='Historical source disagreement; preserve both rank scenarios; no unique first formative.'
        elif route:nextstep=route['next_evidence']
        elif r['blocker']=='base_role_proven_model_gate_not_changed':nextstep='Discriminate inherited grammatical or base form from lexical conversion or independent first formation; do not broaden previous role gate.'
        else:nextstep='Exact archived sense, dated first formation and receiving-language route; retained locators are search inputs, not a certificate. No claim that research is exhausted.'
        result.append({'scope':s,'word':r['word'],'family':r['family'],'language':r['language'],'lexeme':le,'sense':r['sense'],'authority':r['authority'],'protected':r['protected'],'admitted_to_experiment':r['membership_admitted_to_experiment'],'blocker':r['blocker'],'F':[lo,hi],'A':[0,100],'P':[0,hi],'source_IPM':ipm,'current_model_comparisons':cmp,'current_candidate_list_complete':False,'exact_article_loci':r['exact_article_loci'],'prior_pinned_route':route,'prior_protected_review':pr,'retained_evidence_locators':look[s],'next_required_evidence':nextstep,'objective_exhaustion_proven':False,'member_or_model_changed':False})
    db.close();out.mkdir(exist_ok=False);dump(out/'scope-audit.jsonl.gz',result);rec={'schema':'stage643-exact-residual-dependency-audit/1','index_sha256':FINAL,'scope_count':len(result),'protected':sum(r['protected'] for r in result),'ordinary_or_conflict':sum(not r['protected'] for r in result),'scopes_with_retained_exact_locators':sum(bool(r['retained_evidence_locators']) for r in result),'scopes_with_pinned_route_or_protected_review':sum(bool(r['prior_pinned_route'] or r['prior_protected_review']) for r in result),'open_comparisons':sum(sum(not x['strictly_dominated'] for x in r['current_model_comparisons']) for r in result),'scope_audit_sha256':digest(out/'scope-audit.jsonl.gz'),'stage_completed':False};(out/'receipt.json').write_text(canon(rec)+'\n');print(canon(rec))
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
