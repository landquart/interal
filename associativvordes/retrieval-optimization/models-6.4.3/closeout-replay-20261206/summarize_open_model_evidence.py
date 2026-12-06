"""Consolidate exact open scopes and documentary review outcomes without any changes."""
import collections,gzip,hashlib,json,sys
from pathlib import Path
src,p,out=map(Path,sys.argv[1:])
def doc(n):
    with gzip.open(p/n,'rt') as f:return json.load(f)
def jl(f):
    with gzip.open(f,'rt') as q:return list(map(json.loads,q))
def dig(f):
    with f.open('rb') as q:return hashlib.file_digest(q,'sha256').hexdigest()
proofs=[
 ('italian-open-case-audit.json.gz',doc('italian-open-case-audit.json.gz')['rows']),
 ('fr-remaining-formation-audit.json.gz',doc('fr-remaining-formation-audit.json.gz')['residual_scope_review']),
 ('protected-enderru-review.json.gz',doc('protected-enderru-review.json.gz')['scopes']),
 ('fr-competing-exact-tail.jsonl.gz',jl(p/'fr-competing-exact-tail.jsonl.gz')),
 ('fr-role-exact-tail.jsonl.gz',jl(p/'fr-role-exact-tail.jsonl.gz')),
 ('es-critical-holds.jsonl.gz',jl(p/'es-critical-holds.jsonl.gz')),
 ('es-tail-coverage.jsonl.gz',jl(p/'es-tail-coverage.jsonl.gz')),
 ('es-tail-coverage-v2.jsonl.gz',jl(p/'es-tail-coverage-v2.jsonl.gz')),
 ('exact-late-source-holds.jsonl.gz',jl(p/'exact-late-source-holds.jsonl.gz')),
 ('es-specific-remaining.jsonl.gz',jl(p/'es-specific-remaining.jsonl.gz')),
 ('superseded-conflicting-model-claims.json.gz',doc('superseded-conflicting-model-claims.json.gz'))]
review=collections.defaultdict(list); known={}
for name,rows in proofs:
    known[name]=dig(p/name)
    for x in rows:review[x['scope']].append((name,x))
plan=json.loads((src/'plan/plan.json').read_text())
rank=json.loads((src/'rank/receipt.json').read_text())
assert dig(src/'plan/work.jsonl.gz')==plan['work_sha256']
assert dig(src/'index.sqlite')==rank['inputs']['index']==plan['index_sha256']
ids=set(); totals=collections.Counter(); bylang=collections.defaultdict(collections.Counter)
outrows=[]
for x in jl(src/'plan/work.jsonl.gz'):
    i=x['scope']; assert i not in ids; ids.add(i)
    reports=[]
    for name,r in review.get(i,[]):
        r=r|({k:r['prior_evidence'].get(k) for k in ('family','lexeme','sense')} if r.get('prior_evidence') else {})
        assert r['word']==x['word'] and r.get('family',x['family'])==x['family']
        if r.get('lexeme',r.get('lexical_identity')) is not None:assert r.get('lexeme',r.get('lexical_identity'))==x['lexical_identity']
        if r.get('sense') is not None and x.get('sense') is not None:assert r['sense']==x['sense']
        reports.append(dict(packet=name,label=r.get('hold_type',r.get('classification',r.get('status',r.get('residual_review_status',r.get('documentary_review',r.get('role_diagnostic')))))),
             reason=r.get('counter_evidence',r.get('reason',r.get('why',r.get('prior_disposition',r.get('residual_review_basis',r.get('documentary_basis',r.get('paths'))))))),
             sources=r.get('source_links',r.get('evidence_links',r.get('source_urls',r.get('secondary_source_urls',r.get('documentary_leads',r.get('documentary_locators',[]))))))))
    if x['blocker']=='base_role_proven_model_gate_not_changed':key='confirmed_base_or_unmarked_formative_no_model_assigned'
    elif x['blocker']=='protected_model_review':key='protected_or_exact_owner_conflict_kept'
    elif any(y['label'] and ('boundary' in y['label'] or 'distinct_owner_root' in y['label'] or 'owner_retained' in y['label']) for y in reports):key='owner_scope_held'
    elif reports:key='scope_specific_documentary_hold'
    else:key='exact_source_campaign_not_yet_adjudicated'
    totals[key]+=1; bylang[x['language']][key]+=1
    outrows.append(dict(scope=i,lexeme=x['lexical_identity'],sense=x['sense'],family=x['family'],language=x['language'],
                        word=x['word'],status=key,latest_F=x['frequencies']['F_lexeme'],
                        pending_scope_ceiling=x['frequencies']['scope_ceiling'],latest_finite_comparison=x['finite_comparison'],
                        current_comparisons=x['finite_comparison_counts'],current_model_options=x['existing_model_ids'],
                        existing_model_list_complete=x['existing_model_list_complete'],earlier_documentary_reports=reports,
                        retained_for_full_index=True))
assert len(ids)==plan['queue_rows']==sum(totals.values())
summary=dict(schema='stage643-open-model-evidence/1',index_sha256=plan['index_sha256'],plan_work_sha256=plan['work_sha256'],
             rank_model_audit_sha256=rank['output_sha256']['model-audit.jsonl.gz'],raw_queue_rows=len(ids),
             distinct_competition_scopes=rank['counts']['scopes'],counts=dict(totals),counts_by_language={k:dict(v) for k,v in sorted(bylang.items())},
             model_changes=0,membership_changes=0,all_still_retained=True,
             note='Scope-specific hold is not exhaustive proof of irresolvability. Prior rank claims are not reused; only exact-locus/source notes are joined to the current plan.',
             source_receipt_sha256=known,scopes=outrows)
out.write_bytes(gzip.compress((json.dumps(summary,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode(),mtime=0))
print(json.dumps({k:v for k,v in summary.items() if k!='scopes'},ensure_ascii=False,sort_keys=True))
