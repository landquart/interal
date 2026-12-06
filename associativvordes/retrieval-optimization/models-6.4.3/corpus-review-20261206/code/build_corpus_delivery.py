import collections, gzip, hashlib, json, sqlite3, zipfile
from pathlib import Path
D=Path('.')
FINAL=D/'corpus-final-1/index.sqlite'; R=D/'corpus-rank-1'; S=D/'corpus-scope-audit-1'
def sha(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n'
base=D/'review-final-1/index.sqlite';rank=json.loads((R/'receipt.json').read_text());scope=json.loads((S/'receipt.json').read_text());old=json.loads((D/'review-final-1/acceptance.json').read_text());assert rank['input_index_sha256']==sha(FINAL)
con=sqlite3.connect(FINAL.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);con.execute('attach ? as base',(base.resolve().as_uri()+'?mode=ro&immutable=1',));assert con.execute('pragma integrity_check').fetchall()==[('ok',)] and not con.execute('pragma foreign_key_check').fetchall()
assert all(con.execute(f'select count(*) from (select * from {t} except select * from base.{t})').fetchone()[0]==0 and con.execute(f'select count(*) from (select * from base.{t} except select * from {t})').fetchone()[0]==0 for t in ('membership','lexical_identity','residual','owner_model_resolution','ipm_spelling','ipm_source','model','restored_binding_provenance','suspended_experimental_binding'))
assert con.execute('select membership_id,model_id,typed_frequency from binding order by 1').fetchall()==con.execute('select membership_id,model_id,typed_frequency from base.binding order by 1').fetchall()
assert con.execute('select count(*) from ipm_lexeme_source a join base.ipm_lexeme_source b using(lexeme_id,source_id) where a.ipm_lower<>b.ipm_lower or a.lexical_point_ipm is not b.lexical_point_ipm or (b.ipm_upper is not null and a.ipm_upper is not b.ipm_upper)').fetchone()[0]==0
changes=dict(con.execute('select a.language,count(*) from ipm_lexeme_source a join base.ipm_lexeme_source b using(lexeme_id,source_id) where a.ipm_upper is not null and b.ipm_upper is null group by a.language'));assert sum(changes.values())==2021
fchanges=dict(con.execute('select a.language,count(*) from ipm_lexeme a join base.ipm_lexeme b using(id) where a.F_upper<b.F_upper-1e-10 group by a.language'));assert sum(fchanges.values())==598
assert con.execute('select count(*) from ipm_lexeme a join base.ipm_lexeme b using(id) where a.F_lower is not b.F_lower or a.F_upper>b.F_upper+1e-10').fetchone()[0]==0
state=dict(con.execute('select state,count(*) from ipm_lexeme_source group by state')); assert state['verified_exact_contextual_lexical_floor']==268
states=collections.defaultdict(dict)
for l,i,st,n in con.execute('select language,source_id,state,count(*) from ipm_lexeme_source group by 1,2,3'):states[l].setdefault(i,{})[st]=n
old.update(checkpoint_index_sha256=sha(FINAL),frequency_source_totals_by_language=states,frequency_rollup={'bounded_intervals':state['bounded_interval'],'unknown_uppers':state['unknown_upper'],'source_points':state['verified_point'],'contextual_lower_bounds':state['verified_exact_contextual_lexical_floor'],'finite_intervals_added_including_contextual':sum(changes.values())},corpus_delta={'source_intervals_by_language':changes,'F_narrowed_by_language':fchanges,'new_positive_points':0,'raw_recovered_sources':5,'CORPES_original_http_status':403,'German_lowercase_aggregate_verified':276672,'German_exact_aggregate_reconciled':262191},scope_dependency_audit=scope,heritage_scenarios_sha256=rank['heritage_scenarios_sha256'],nav_sensitivity_sha256=rank['nav_sensitivity_sha256'],prior_22_nav_bindings_held_for_review_not_mutated=True,rank_sha256=rank['rank_sha256'],ranks={'admitted_only':rank['counts']['admitted_finite_winners'],'captured_under_additional_verified_bounds':rank['counts']['captured_finite_winners'],'documented_only':rank['counts']['documented_winners'],'full_scope_certified':0,'internal_open_comparisons_not_added_to_external_lanes':rank['counts']['open_comparisons']},top_five={'family_language_cases_with_a_finite_comparison':rank['top5_cases'],'not_a_unique_top_five_even_within_finite_comparison':rank['ambiguous_finite_top5'],'models_with_paired_A_evidence_in_comparison':0},validation={'main_tests_passed':451,'additional_tests_passed':14,'additional_skipped':5,'two_independent_database_rank_and_scope_replays_match':True,'sqlite_integrity_ok':True,'foreign_keys_ok':True,'corpus_checkpoint_resume_verified':True},stage_completed=False,production_changed=False,methodology_changed=False,owner_decisions_changed=False)
con.close();(D/'corpus-final-1/acceptance.json').write_text(canon(old));assert sha(D/'corpus-final-2/index.sqlite')==sha(FINAL)
prior=Path('/mnt/data/Interal_643_verified_closeout_review_20261206.zip'); prior_sha=sha(prior)
readme=f'''Interal 6.4.3 — verified corpus continuation, 2026-12-06. NOT stage acceptance.\n\nindex.sqlite: {sha(FINAL)}\nPrevious recovery archive: {prior.name}, SHA256 {prior_sha}.\nThis archive includes all new replay code, exact source-row proofs, current model ranks, two heritage hypotheses plus the retained ThLL alternative, NAV sensitivity and per-scope dependency audit. Prior proofs/queue are copied without changes under prior/ (previous SQLite remains in the previous archive, available for rollback).\n\nUse the pinned repository research code at e91d9feb0ea5ebfebb5e2e41047e6b679c34d559 plus prior rank module from prior/code/rank_closeout_frequency.py. PYTHONPATH must include models-6.4.3 and its closeout-replay-20261206 subdirectory. Restore the directory layout in replay_corpus_chain.py; supply the baseline checkpoint, frozen ranking and candidate packets, approved frequency SQLite and source archive. Raw public source files (not redistributed here) are retrieved by the source-lock GitHub Actions workflows; hash pins are in proof/*/index.json. Run code/replay_corpus_chain.py WORKDIR PACKDIR 1 or 2. Existing checkpoints are accepted only after digest verification; absent stages replay in a temporary directory, checked then renamed. Full source scans and DB/rank/queue audit were independently performed twice before creating the archive.\n\nNo new member or model assignment. 2021 original-source upper bounds from five recovered files, 598 lexeme F upper bounds narrowed, +6 admitted-pool representatives and +2 captured-pool representatives. 21 protected scopes, one unresolved historical conflict and 64 ordinary scopes; 429 open finite comparisons. A/P evidence and global horizon remain unproved. No changes to owner decisions, methodology, benchmark or production. CORPES original retrieval failed HTTP 403.\n'''
path=Path('/mnt/data/Interal_643_corpus_audited_20261206.zip'); manifest={}
with zipfile.ZipFile(path,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z,zipfile.ZipFile(prior) as pz:
    def put(n,b):
        assert n not in manifest;manifest[n]=hashlib.sha256(b).hexdigest();z.writestr(n,b)
    def file(n,p):
        assert n not in manifest;manifest[n]=sha(p);z.write(p,n)
    put('README.txt',readme.encode());file('index.sqlite',FINAL);file('acceptance.json',D/'corpus-final-1/acceptance.json')
    for p in sorted(R.iterdir()):file('rank/'+p.name,p)
    for p in sorted(S.iterdir()):file('residual/'+p.name,p)
    for d in ('ru-upper-1','lemma-upper-1','dlex-upper-1','corpus-final-1','ru-rank-1','lemma-rank-1'):
        for p in sorted((D/d).iterdir()):
            if p.suffix!='.sqlite' and p.name!='acceptance.json':file('proof/'+d+'/'+p.name,p)
    for n in ('mass_ru_original_upper.py','mass_original_lemma_upper.py','mass_dlex_folded_upper.py','replay_ru_original_rank.py','replay_lemma_original_rank.py','preserve_contextual_floor_labels.py','replay_final_corpus_audit.py','audit_all_current_scopes.py','replay_corpus_chain.py','build_corpus_delivery.py'):file('code/'+n,D/n)
    for name in pz.namelist():
        if name!='index.sqlite':put('prior/'+name,pz.read(name))
    for name in ('ru-upper-1.log','ru-upper-2.log','ru-rank-1.log','ru-rank-2.log','lemma-collect-1.log','lemma-collect-2.log','lemma-apply-1.log','lemma-apply-2.log','lemma-rank-1.log','lemma-rank-2.log','dlex-upper-1.log','dlex-upper-2.log','corpus-rank-1.log','corpus-rank-2.log','corpus-test-main.log','corpus-test-extra.log'):file('verification/'+name,D/name)
    for name in ('ru-upper','ru-rank','lemma-upper','lemma-rank','dlex-upper','corpus-final','corpus-rank','corpus-scope-audit'):
        a,b=D/(name+'-1'),D/(name+'-2');common=sorted(set(x.name for x in a.iterdir())&set(x.name for x in b.iterdir()));assert all(sha(a/x)==sha(b/x) for x in common);put('verification/'+name+'-parity.json',canon({x:sha(a/x) for x in common}).encode())
    z.writestr('SHA256SUMS.json',canon(manifest))
with zipfile.ZipFile(path) as z:
    assert z.testzip() is None
    assert set(z.namelist())==set(manifest)|{'SHA256SUMS.json'}
    for n,h in manifest.items():
        with z.open(n) as f:assert hashlib.file_digest(f,'sha256').hexdigest()==h,n
print(canon({'archive':str(path),'bytes':path.stat().st_size,'sha256':sha(path),'manifest_sha256':hashlib.sha256(canon(manifest).encode()).hexdigest(),'acceptance_sha256':sha(D/'corpus-final-1/acceptance.json'),'index_sha256':sha(FINAL),'source_intervals':changes,'F_narrowed':fchanges,'members':len(manifest)}))
