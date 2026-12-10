"""Reopen the original archived and current exact English ejective RUP model roster."""
import hashlib,json,sqlite3,sys
from pathlib import Path
DB,OWNER=map(Path,sys.argv[1:])
def full(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def ro(p):
 c=sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON');return c
def h(s):return hashlib.sha256(s.encode()).hexdigest()
parent='55c1b72735d3b16107af77cbaddcfada5408ec3a6780930231fdc8e37e6a4a11'
owner='dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1'
assert full(DB)==parent and full(OWNER)==owner
c,o=ro(DB),ro(OWNER)
M='stage643:model:rup:en:prefix:out:ex'; S='stage643:model:rup:en:latin-pivot:eruptio'
family='et11:family:rup'; lan='en'
W='et11:lexeme:10064'; O='et11:lexeme:10065'
F=29.510156838716807; G=28.974913441961142
tables=[f'stage643_{x}_disposition' for x in ('original_cap_model','shared_head','extended_POS','archive_POS','archive_head','locator_POS')]
def one(db,query,*args):x,=db.execute(query,args).fetchall();return x
owner_archive=o.execute('SELECT id,word,lexeme_id,sense_id,role,model_id,status FROM archival_diagnostic WHERE language=? AND family=? AND instr(lower(word),?)>0 ORDER BY id',(lan,family,'erupt')).fetchall()
assert [(x[0],x[1]) for x in owner_archive]==[('et11:membership:10064','erupt'),('et11:membership:10065','eruption')] and [x[4] for x in owner_archive]==['representative','member'] and all(x[6]=='derivative_working_only' for x in owner_archive)
assert o.execute('SELECT id FROM owner_entry WHERE language=? AND instr(lower(word),?)>0',(lan,'erupt')).fetchall()==[]
r,t={},{};
for n,m,x,f in (('10064',M,W,F),('10065',S,O,G)):
 sid='et11:membership:'+n
 a=one(c,'SELECT m.id,m.lexeme_id,m.sense_id,b.model_id,b.F_lower,b.F_upper,b.typed_frequency,m.payload FROM membership m JOIN binding b ON b.membership_id=m.id WHERE m.id=?',sid)
 assert a[:-1]==(sid,x,'et11:sense:'+n,m,f,f,1)
 assert c.execute('SELECT membership_id FROM binding WHERE model_id=? ORDER BY membership_id',(m,)).fetchall()==[(sid,)]
 r[sid]={'live_binding':a[:-1],'payload_sha256':h(a[-1])}
q,=one(c,'SELECT payload FROM stage643_owner_postroot_batch_model_split WHERE legacy_model=?',M);a=json.loads(q)
assert a['authority']=='user_direct_correction' and a['legacy_model_survives'] and a['no_historical_membership_or_frequency_mutation'] and not a['archived_original_competitors_require_scope_routing']
assert a['exact_scope_routing']=={'et11:membership:10064':M,'et11:membership:10065':S}
assert all(z['F']==[F,F] if z['word']=='erupt' else z['F']==[G,G] for z in a['original_admitted_binding_locks'].values())
assert c.execute('SELECT revision FROM stage643_owner_postroot_batch_model_split_history WHERE legacy_model=?',(M,)).fetchall()==[]
rankrows=[];archive={}
for rank in ('stage643_model_rank','stage643_working_rank'):
 for table in tables:
  p,=one(c,f'SELECT payload FROM "{table}" WHERE model=? AND rank_table=?',M,rank);u=json.loads(p)
  assert u['recorded_competitors']==[] and not u.get('global_certified',False) and not u.get('coverage_complete',False)
  archive.setdefault(table,{})[rank]={'payload_sha256':h(p),'explicit_recorded_edges':[]}
 old_rank,old_pool=a['original_rank'][rank]; x,y=map(json.loads,(old_rank,old_pool))
 assert x['strict_representative_within_documented_and_recorded_residual_pool']==y['strict_recorded_representative']==W
 assert x['documented_candidates']==[{'F':[F,F],'lexeme':W,'typed_frequency':True,'word':'erupt'},{'F':[G,G],'lexeme':O,'typed_frequency':True,'word':'eruption'}]
 assert not y['coverage_complete'] and not y['global_certified'] and y['recorded_competitors']==[] and y['unbounded_or_overlapping_recorded_competitors']==[]
 rank_raw,=one(c,f'SELECT payload FROM "{rank}" WHERE model=?',M)
 pool_raw,=one(c,'SELECT payload FROM stage643_current_recorded_pool WHERE model=? AND rank_table=?',M,rank)
 d,y=map(json.loads,(rank_raw,pool_raw))
 assert y['status']=='coverage_recheck_required' and y['recorded_competitors']==y['unbounded_or_overlapping_recorded_competitors']==[] and y['representative_F_lower']==F and not y['coverage_complete'] and not y['global_certified']
 assert d['new_or_changed_model_competitor_coverage_requires_recheck'] and d['documented_representative']==W and d['frequency_bounds']==[F,F]
 assert d['documented_candidates']==x['documented_candidates'][:1]
 assert all(not d[q] for q in ('open_internal_competitors','open_external_competitors','open_prior_competitors'))
 rankrows.append({'rank_table':rank,'current_rank_sha256':h(rank_raw),'current_pool_sha256':h(pool_raw),'original_rank_sha256':h(old_rank),'original_pool_sha256':h(old_pool),'model':M,'representative':W,'F_lower':F,'recorded_competitors_unchanged':[]})
xt=[]
for id,p in c.execute("SELECT id,payload FROM stage643_v181_reconciled_census WHERE json_extract(payload,'$.language')=? AND json_extract(payload,'$.family')=? ORDER BY id",(lan,family)):
 u=json.loads(p); ref=u['reference']; assert 'erupt' not in ref.casefold() and M not in p and S not in p
 xt.append({'id':id,'reference':ref,'payload_sha256':h(p),'earlier_routes_preserved':sorted({x['model'] for x in u['all_prior_source_roles']})})
assert len(xt)==23
scan={}
for table in ('stage643_v181_comparison_routes','stage643_v181_documented_prefix_candidates','stage643_v181_exact_donor_and_scope_proofs','stage643_v181_supplementary_review','stage643_national_competitor_evidence','stage643_national_history_evidence'):
 z=one(c,f'SELECT count(*) FROM "{table}" WHERE instr(payload,?)>0 OR instr(payload,?)>0',M,S)[0]
 assert z==0
 scan[table]=0
print(json.dumps({'schema':'stage643-d240-en-erupt-recorded-roster/1','parent_D240':parent,'owner_original_archive':owner,'owner_archive_exact_head_roster':owner_archive,
 'exact_current_bindings':r,'owner_event_sha256':h(q),'owner_packet_sha256':a['packet_sha256'],'owner_partition':a['exact_scope_routing'],
 'archive_dispositions':archive,'recorded_roster_scope_only':True,'candidate_inventory_exhaustiveness_claimed':False,
 'v181_exact_en_rup_saved_candidate_inventory':xt,'additional_exact_match_counts':scan,
 'proposed_rank_only_rows':rankrows,'global_certified':False,'coverage_complete':False,'DB_writes':0},ensure_ascii=False,indent=2,sort_keys=True))
