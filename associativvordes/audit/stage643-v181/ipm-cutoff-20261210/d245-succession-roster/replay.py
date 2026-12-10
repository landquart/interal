"""Reconcile both exact owner and frozen comparator projections; read only."""
import hashlib,json,math,sqlite3,sys
from pathlib import Path
src,triage=map(Path,sys.argv[1:])
def H(x):return hashlib.sha256(x.encode()).hexdigest()
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from apply_bounds import logical_hash
PARENT='653d1d043949763249314b928577755eb630fdbcfedcecfbc266882a1c324c6d'
c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
assert logical_hash(c,{'stage643_model_rank','stage643_working_rank','stage643_current_recorded_pool','stage643_exact_national_recorded_rosters_d244'})==PARENT
def p(t,q,args):
 r,=c.execute('SELECT payload FROM '+t+' WHERE '+q,args).fetchone()
 return json.loads(r),H(r)
m='stage643:model:ced:en:latin-pivot:successio'
other='stage643:model:ced:en:latin-pivot:successus'
old='stage643:model:ced:en:prefix:under:sub'
pool='stage643_current_recorded_pool'
ot='stage643_owner_postroot_batch_model_split'
rank=('stage643_model_rank','stage643_working_rank')
A=['stage643_'+j+'_disposition' for j in ('original_cap_model','shared_head','extended_POS','archive_POS','archive_head','locator_POS')]
pr,=[x for x in json.loads(triage.read_text()) if x['model']==m]
F=38.62939699204442
assert pr['floor']==F and pr['old']==old
E0,H0=p(ot,'legacy_model=?',(old,));E1,H1=p(ot+'_history','legacy_model=? and revision=?',(old,149))
assert c.execute('SELECT revision FROM '+ot+'_history WHERE legacy_model=? ORDER BY revision',(old,)).fetchall()==[(149,)]
assert E1['predecessor_owner_events']==[dict(event_sha256=H0,packet_sha256=E0['packet_sha256'],revision=125,survives=True)]
assert all(e['authority']=='user_direct_correction' and e['no_historical_membership_or_frequency_mutation'] and not e['comparator_arrays_copied_to_children'] for e in [E0,E1])
def member(i):
 k='et11:membership:'+str(i)
 r,=c.execute('select m.id,m.lexeme_id,m.sense_id,b.model_id,m.payload from membership m join binding b on m.id=b.membership_id where m.id=?',(k,)).fetchall()
 return dict(scope=r[0],lexeme=r[1],sense=r[2],model=r[3],source_sha256=H(r[4]),word=json.loads(r[4])['word'],gloss=json.loads(r[4])['gloss'])
members={i:member(i) for i in [2458,2459,2465,2466]}
assert {i:members[i]['model'] for i in members}=={2458:old,2459:m,2465:other,2466:other}
assert [E1['exact_owner_rows'][members[i]['scope']]['branch'] for i in (2465,2466)]==['successus','successus']
assert E0['exact_owner_rows'][members[2459]['scope']]['branch']=='successio'
assert (E0['exact_scope_routing']|E1['exact_scope_routing'])=={q['scope']:q['model'] for q in members.values()}
refs={'megasuccessful\tadj':(312943,'From mega- + successful.',('time-megasuccessful.html','ahd-successful.html')),
      'successfully\tadv':(52405,'From successful + -ly.',('ahd-successful.html',))}
proofs={}
for ref,(n,edge,req) in refs.items():
 (cid,raw),=c.execute("select id,payload from stage643_v181_reconciled_census where json_extract(payload,'$.reference')=?",(ref,)).fetchall()
 d=json.loads(raw);s,=d['slots'];assert not d['supplementary_slots'] and s['status']=='documented_formation_admission_separate'
 j,=c.execute("select payload from stage643_v96_exact_fin_success_natura_and_cursus where reference=?",(ref,)).fetchone()
 v=json.loads(j);q=v['underlying_source']
 assert v['classification']=='documented_exact_original_donor_first_event' and not v['membership_admitted']
 assert s['source']==[q['source_archive_sha256'],q['source_line'],q['source_slot'],q['source_line_sha256'],q['source_sense']]
 assert s['source'][1]==n and s['source'][2]==0 and q['source_etymology'].endswith(edge)
 assert q['base_scope']['live_scope']==members[2466]['scope'] and q['base_scope']['id']==members[2466]['sense']
 cite={x['path']:x for x in q['sources']}; assert set(req)<=cite.keys()
 assert 'Latin successus' in cite['ahd-success.html']['markers']
 proofs[ref]=dict(exact_census_id=cid,census_sha256=H(raw),source_slot=s['source'],gloss=s['glosses'],literal_formation=edge,
  original_role_sha256=H(j),historical_model=q['model'],source_role_admission_unchanged=True,exact_owner_successful_anchor=members[2466],
  active_other_model=other,sources=[cite[k] for k in sorted(cite)])
I='s642:membership:ce359a15cad3dbaa7f26d9c4a5be9333842f3d804f302863be69f7c6c87d2935'
a,ar=p('intake_identity','id=?',(I,));z,zr=p('residual','id=?',(I,))
assert a['word']==z['word']=='cedural' and not z['model_certified'] and not c.execute('select * from binding where membership_id=?',(I,)).fetchall()
il=a['lexeme_id']; assert c.execute('select kind from ipm_scope where id=? order by kind',(I,)).fetchall()==[('admitted_unbound',),('fixed642',)]
ip,ih=p('ipm_lexeme','id=?',(il,));fr,fh=p('stage643_frequency_replay','lexeme_id=?',(il,))
srows=c.execute('select source_id,ipm_lower,ipm_upper,lexical_point_ipm,evidence from ipm_lexeme_source where lexeme_id=? order by source_id',(il,)).fetchall()
assert len(srows)==4 and all(r[1]==0 and r[3] is None and not json.loads(r[4])['conflicts'] for r in srows)
di={x[0]:[x[1],x[2]] for x in srows}; assert ([None,0.,0.,.055796]==[x[1] for x in di.values()]) and di==ip['IPM']==fr['IPM']
cf=(100+100*math.log1p(.055796)/math.log(301))/3
assert abs(cf-ip['F'][1])<1e-12 and ip['F']==fr['F'] and cf<F
proofC=dict(scope=I,lexeme=il,word=a['word'],intake_sha256=ar,residual_sha256=zr,ipm_scope_sha256=ih,replay_sha256=fh,
 range_F=ip['F'],verified_source_intervals=di,source_evidence_sha256={r[0]:H(r[4]) for r in srows},new_membership_or_model=False)
rows=[]
for t in rank:
 live,lq=p(pool,'rank_table=? AND model=?',(t,m));r,lr=p(t,'model=?',(m,))
 assert live['status']=='coverage_recheck_required' and not live['coverage_complete'] and not live['global_certified'] and not live['unbounded_or_overlapping_recorded_competitors']
 assert live['representative_F_lower']==F and live['documented_representative']==r['documented_representative']==members[2459]['lexeme']
 cd,=r['documented_candidates'];assert cd['typed_frequency'] and cd['F']==[F,F]
 assert not r['open_internal_competitors'] and not r['open_prior_competitors']
 arcs={};all=None
 for at in A:
  aj,ah=p(at,'rank_table=? and model=?',(t,old));kk=aj['recorded_competitors']
  assert len(kk)==(6 if t==rank[0] else 5)
  if all is None:all=kk
  assert kk==all
  arcs[at]=ah
 orig=[]
 for e,eh in [(E0,H0),(E1,H1)]:
  rr,qq=e['original_rank'][t]
  assert json.loads(qq)['recorded_competitors']==all
  orig.append(dict(event_sha256=eh,original_rank_sha256=H(rr),original_pool_sha256=H(qq)))
 aj,oo=p(pool,'rank_table=? AND model=?',(t,old))
 assert aj['representative_F_lower']==0.0
 prevB=[x for x in all if x[0]=='internal']; remaining=[]
 for x in all:
  if x[0]=='internal':
   assert x==['internal',I,100.,100.]
   assert ['internal',I,100.,ip['F'][1]] in aj['recorded_competitors']
   remaining.append([x[1],ip['F'][1]])
  elif x[1] not in proofs:
   assert x[-1]<F
   remaining.append([x[1],x[-1]])
 assert bool(prevB)==(t==rank[0])
 same,=live['recorded_competitors'];assert same[1]=='successional\tadj' and same in all
 assert {x[1] for x in all if x[0]=='external' and x[-1]>=F}==proofs.keys()
 assert max(x[1] for x in remaining)==34.12625744034377<F
 rows.append(dict(rank_table=t,model=m,winner=members[2459]['lexeme'],F_lower=F,live_rank_sha256=lr,live_q_sha256=lq,
  predecessor_q_sha256=oo,owner_originals=orig,archived=arcs,maximum_possible_F=max(x[1] for x in remaining),
  residual_with_effective_F=remaining,archived_full_comparator_roster=all,global_certified=False,coverage_complete=False))
print(json.dumps(dict(schema='interal-d245-succession-recorded-only/1',D244_logical_sha256=PARENT,proposed_rank_only_rows=rows,owner_partition=members,
 alternate_documents=proofs,internal_archive_frequency_proof=proofC,rank_scope='frozen recorded comparisons and exact owner archived rosters only',
 DB_writes=0,production_changed=False,global_certified=False,coverage_complete=False),sort_keys=True,ensure_ascii=False,indent=2))
