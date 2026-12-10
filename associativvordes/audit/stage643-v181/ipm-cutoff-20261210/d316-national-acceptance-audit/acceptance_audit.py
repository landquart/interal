"""Non-circular acceptance audit: does not infer a full stage from a candidate queue."""
import collections,hashlib,json,sqlite3,subprocess,sys
from pathlib import Path
src,view,prioritize=sys.argv[1:]
db=sqlite3.connect(Path(src).resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
db.execute('pragma query_only=ON')
def H(x):return hashlib.sha256(x.encode()).hexdigest()
q=json.loads(subprocess.check_output([sys.executable,prioritize,src,view]))
root=dict(db.execute('SELECT id,payload FROM stage643_national_residual_reconciliation ORDER BY id'))
archives=dict(db.execute('SELECT id,payload FROM stage643_national_archive_reconciliation ORDER BY id'))
assert len(root)==36 and len(archives)==23
stats=collections.Counter(); arstats=collections.Counter(); langstats=collections.Counter(); joined=set()
rs=[]
for x,raw in root.items():
 o=json.loads(raw); assert not o['changed_frequency'] and not o['changed_membership']
 stats[o['status']]+=1
 rs.append(dict(id=x,SHA=H(raw),disposition=o['status'],language=o['language'],protected=o['locked'],model=o.get('model')))
ar=[]
for x,raw in archives.items():
 o=json.loads(raw); assert o['archive']==x and not o['proves_competitor_completeness'] and not o['proves_frequency_completion']
 scope=o['statuses']; assert all(k in root and json.loads(root[k])['status']==s for k,s in scope.items())
 joined.update(scope)
 arstats[o['disposition']]+=1; langstats[o['language']]+=1
 ar.append(dict(id=x,SHA=H(raw),family=o['family'],language=o['language'],disposition=o['disposition'],linked_residual_states=scope))
assert len(joined)==27 and langstats=={'en':17,'de':5,'ru':1}
p='(\'en\',\'de\',\'ru\')'
mem=dict(db.execute('SELECT language,COUNT(*) FROM membership WHERE language IN '+p+' GROUP BY language'))
norm=dict(db.execute('SELECT language,COUNT(*) FROM stage643_v313_effective_development_models WHERE language IN '+p+' GROUP BY language'))
unbound=[tuple(x) for x in db.execute('SELECT m.id,m.language,json_extract(m.payload,\'$.word\') FROM membership m LEFT JOIN binding b ON b.membership_id=m.id WHERE m.language IN '+p+' AND b.membership_id IS NULL ORDER BY m.id')]
assert unbound==[('et11:membership:1127','en','fetish')]
ex,prot=db.execute("SELECT payload,protected FROM residual WHERE id='et11:membership:1127'").fetchone()
exp=json.loads(ex)
assert prot==1 and exp['scope']=='et11:membership:1127' and exp['status']=='protected_owner_exclusion_applied_to_experiment'
assert not exp['automatic_reopening'] and exp['keep_archived_membership_and_frequency'] and len(exp['source_audit_sha256'])==64

ranks={}
for t in ('stage643_model_rank','stage643_working_rank'):
 cnt,strict=db.execute("SELECT COUNT(*),SUM(json_extract(payload,'$.strict_recorded_representative') IS NOT NULL) FROM stage643_current_recorded_pool WHERE rank_table=? AND json_extract(payload,'$.language') IN "+p,(t,)).fetchone()
 ranks[t]={'recorded_model_pools':cnt,'recorded_only_strict':strict,'no_strict_recorded_result':cnt-strict,'global_inventory_certified':False}
assert sum(norm.values())==1988 and all(x['recorded_model_pools']==1988 for x in ranks.values())
srcs=list(db.execute('SELECT id,language,category,sha256,available,payload FROM ipm_source ORDER BY id'))
assert len(srcs)==23 and all(a==1 and len(h)==64 and json.loads(payload)['lock']['sha256']==h for _,_,_,h,a,payload in srcs)
ipm_diffs=[
 ("negative_or_inverted_row","SELECT COUNT(*) FROM ipm_lexeme_source WHERE ipm_lower<0 OR ipm_upper<ipm_lower"),
 ("typed_without_rescan",'SELECT COUNT(*) FROM ipm_lexeme_source a LEFT JOIN stage643_ipm_rescan b ON a.lexeme_id=b.lexeme_id AND a.source_id=b.source_id WHERE b.lexeme_id IS NULL'),
 ("rescan_without_typed",'SELECT COUNT(*) FROM stage643_ipm_rescan a LEFT JOIN ipm_lexeme_source b ON a.lexeme_id=b.lexeme_id AND a.source_id=b.source_id WHERE b.lexeme_id IS NULL'),
 ("rescan_checksum_drift", "SELECT COUNT(*) FROM stage643_ipm_rescan r JOIN ipm_source s ON s.id=r.source_id WHERE json_extract(r.payload,'$.source_sha256') IS NOT NULL AND json_extract(r.payload,'$.source_sha256')<>s.sha256")
]
ipm_issues={k:db.execute(sql).fetchone()[0] for k,sql in ipm_diffs}
assert not any(ipm_issues.values())
ipm={'locked_sources':[{ 'id':i,'language':l,'category':cat,'SHA':h} for i,l,cat,h,_,_ in srcs],
     'original_replay_meta':dict(db.execute("SELECT key,value FROM ipm_replay_meta WHERE key like '%sha256'")),
     'frequency_rows_exact_pair_join':db.execute('SELECT COUNT(*) FROM ipm_lexeme_source').fetchone()[0],
     'integrity_issues':ipm_issues,'whole_corpora_recomputed':False,'all_senses_representative_certified':False}
criteria=[
 (1,'reconciled_original_scope','All 36 retained and classified; some remain historically or procedurally held.'),
 (2,'reconciled_original_scope','All 23 archive groups mapped to their 27 unique original residual records; not a certification of frequencies or open rivals.'),
 (3,'active_bindings_with_one_owner_exclusion','Only ordinary missing binding in the table belongs to a verified exact owner-excluded archive scope; preserved, not re-admitted.'),
 (4,'open','The current exact native development queue has untreated scopes; not all external/internal word checks are exhausted.'),
 (5,'partially_verified','One verbatim Latin model-identity duplicate is resolved by a development alias; absence of other systemic issues not asserted.'),
 (6,'partially_verified','Resolved documentary work integrated; some known historical carriers lack authorized model registration.'),
 (7,'partial_or_separate','Frequency receipts intact; unresolved new lexical identity or sense data cannot be manufactured from spelling counts.'),
 (8,'partially_verified','Both projections separate and audited; recorded exhaustion is not a global unique representative certificate.'),
 (9,'open','Whole-index handoff awaits remaining exact documented and uncertainty routing work.'),
 (10,'open','Remaining scopes are not exhaustively demonstrated permanently unresolvable.'),
 (11,'checkpoint_verified_only','Per-checkpoint replay and tests do not certify a final all-stage dataset.'),
 (12,'working_branch_only','Verified snapshots are published; final accepted stage has not been published.')
]
print(json.dumps(dict(basis=view,active_national_memberships=mem,effective_national_model_groups=norm,original_36_scope_states=dict(stats),original_23_archive_states=dict(arstats),archive_languages=dict(langstats),
 archived_dependency_unique_count=len(joined),one_excluded_unbound_exact_scope={'record':unbound[0],'owner_record_sha256':H(ex)},archived_locked_receipts=ar,residual_locked_receipts=rs,
 rank_separate_projections=ranks,locked_frequency_projection=ipm,exact_development_unresolved_native=q['exact_unresolved_scope_counts'],P_upper_rule_if_A_is_unknown='P=F*A/100; 0<=A<=100 gives P in [0,F_upper], not a winning or pruning certificate',
 acceptance_criteria=[dict(number=n,state=s,why=w) for n,s,w in criteria],stage_complete=False,global_certified=False,production_changed=False),
 ensure_ascii=False,sort_keys=True,indent=2))
