"""Read-only owner/archival comparison proof for EN CLAM and RID."""
import hashlib,json,sqlite3,sys
from pathlib import Path
here=Path(__file__).resolve().parent
def h(s):return hashlib.sha256(s.encode()).hexdigest()
raw0=Path(sys.argv[2]).read_text(); lock0=(here/'locks.json').read_text()
assert h(lock0)=='2a6c1941711220db8ba0d255d1c076de562468db846ded73280cb85064a17eb6'
assert h(raw0)=='472c6f3adcf828ef5cbe1c837e2865014b6ca9edc12178740fdc0b29e5a5ca94'
locks=json.loads(lock0);source=json.loads(raw0); heads=source['heads']
assert source['line_count']==1499161
T=('stage643_model_rank','stage643_working_rank')
A=('stage643_original_cap_model_disposition','stage643_archive_head_disposition','stage643_archive_POS_disposition')
P='stage643_current_recorded_pool'
HOLD=('stage643_v181_reconciled_census','residual','direct_model_review','direct_preferred_model','stage643_v181_exact_donor_and_scope_proofs','stage643_v181_comparison_routes')
C='stage643_owner_postroot_batch_model_split'
MODELS={'stage643:model:clam:en:latin-pivot:proclamatio':'et11:lexeme:2722','stage643:model:rid:en:latin-pivot:derisor':'et11:lexeme:10030'}
OX='https://www.oxfordlearnersdictionaries.com/us/definition/english/derisive'
DEC='https://media.ca7.uscourts.gov/cgi-bin/rssExec.pl?Path=Y2004%2FD03-15%2FC%3A02-2204%2FJ%3A_%3Aaut%3AT%3Aop%3AN%3A0%3AS%3A0&Submit=Display#page=16'
FTC='https://www.ftc.gov/system/files/documents/public_events/644921/homeopathic_medicine_workshop_transcript_9-21-15.pdf#page=58'
LS='https://alatius.com/ls/index.php?id=13306'
LEW='https://i2i.org/wp-content/uploads/2017/11/1874_Chambers_Etymological.pdf#page=128'
FORMATION={'proclaimer':('From proclaim + -er.',2, [DEC,FTC], 'proclaim verb, frozen both readings; public statement specific independent usage and explicit naming via proclaiming; not proclamatio'),
'derider':('From deride + -er.',1,[LEW,LS],'direct English formation on deride, not the Latin agent noun derisor'),
'derisiveness':('From derisive + -ness.',2,[OX,LS], 'both documented alternatives (deris- participial stem, or the English noun derision by analogy) bypass derisor; Oxford precludes certification of sibling derisio'),
'prospector':('From prospect + -or.',1,[],'mining verb prospect itself converts from a noun from Latin prospectus; no child exclusion'),
'suspective':('From suspect + -ive.',2,['https://eprints.soas.ac.uk/15639/1/Rangelov_3453.pdf#page=151'],'ordinary suspect-based scope documented, Korean technical naming historical gate persists')}
assert 'From the participle stem of Latin dērīdeō' in next(x for x in heads['derisive'] if x['pos']=='adj')['etymology_text']
assert "The verb is from the noun" in next(x for x in heads['prospect'] if x['line']==124749)['etymology_text']
def q(c,sql,a=()): return c.execute(sql,a).fetchall()
def cell(c,t,k,*args):
 (r,),=q(c,f'SELECT payload FROM {t} WHERE {k}',args);return r
def prove(c,cfg):
 old=cfg['predecessor']; projections=[]
 status={}; ids={}; current={}
 events=q(c,f'SELECT revision,payload FROM {C}_history WHERE legacy_model=? ORDER BY revision',(old,))
 assert not q(c,f'SELECT 1 FROM {C} WHERE legacy_model=?',(old,))
 assert {str(rev):h(e) for rev,e in events}==cfg['event_hashes']
 for i,(rev,e) in enumerate(events):
  d=json.loads(e)
  rt,lx,om,ex=(d[k] for k in ('exact_scope_routing','original_admitted_binding_locks','original_membership_payloads','exact_owner_rows'))
  assert d['authority']=='user_direct_correction' and d['no_historical_membership_or_frequency_mutation'] and not d['comparator_arrays_copied_to_children']
  assert d['legacy_model_survives']==(old in rt.values()) and not d['suspended_scope_locks_kept_on_legacy'] and not d['strict_or_global_certification_preserved']
  assert rt.keys()==lx.keys()==om.keys() and set(ex)=={s for s,m in rt.items() if m!=old}
  if i: assert set(rt)=={s for s,m in status.items() if m==old}
  for s,a in lx.items():
   j=json.loads(om[s]); it=(a['lexeme'],a['sense'],a['word'])
   assert it==(j['lexeme'],j['sense'],j['word']) and j['scope']==s==a['scope']
   assert s not in ids or ids[s]==it
   ids[s]=it
  for s,a in ex.items():
   m=rt[s]; z=cell(c,'stage643_owner_postroot_batch_scope_route_history',
      'revision=? AND scope=? AND legacy_model=? AND child_model=?',rev,s,old,m)
   x=json.loads(z)
   assert h(z)==cfg['move_locks'][s] and x['exact_owner_row']==a and x['original_membership_payload']==om[s] and x['packet_sha256']==d['packet_sha256']
   assert a['scope']==s and a['new_model']==m and a['old_model']==old
   assert not q(c,'SELECT 1 FROM stage643_owner_postroot_scope_route_supersessions WHERE scope=?',(s,))
  for t in T:
   r,p=map(json.loads,d['original_rank'][t]);cohort={ids[s][0] for s in rt}
   assert r['model']==p['model']==old and p['recorded_competitors']==cfg['roster'][t]
   assert r['open_internal_competitors']==r['open_prior_competitors']==[]
   assert all(x in [v[1:3] for v in cfg['roster'][t]] for x in r['open_external_competitors'])
   assert {x['lexeme'] for x in r['documented_candidates']}==cohort
  status.update(rt)
 assert status==cfg['status']
 for t in T:
  for a in A:
   y=cell(c,a,'rank_table=? AND model=?',t,old); j=json.loads(y)
   assert h(y)==cfg['archive_sha256'][t][a] and j['model']==old and j['recorded_competitors']==cfg['roster'][t] and not j['global_certified']
   assert {x['lexeme'] for x in j.get('documented_candidates',[])} in (set(),{x[0] for x in ids.values()})
 for s,m in status.items():
  bs,=q(c,'select b.model_id,m.lexeme_id,m.sense_id,i.word,b.F_lower,b.F_upper,b.typed_frequency from binding b join membership m on m.id=b.membership_id join lexical_identity i on i.id=m.lexeme_id where b.membership_id=?',(s,))
  assert bs[:4]==(m,*ids[s]) and h(cell(c,'membership','id=?',s))==cfg['membership_pins'][s]
  assert q(c,'select membership_id from binding where model_id=?',(m,))==[(s,)]
  assert not q(c,'select 1 from suspended_experimental_binding where model_id=? OR scope=?',(m,s))
  assert h(cell(c,'model','id=?',m))==cfg['model_pins'][m]
  current[m]=(s,bs)
 edgeproof={}
 for ref,pin in cfg['census_pins'].items():
  name,pos=ref.split('\t'); formation,n,external,contrast=FORMATION[name]
  z=cell(c,'stage643_v181_reconciled_census',"json_extract(payload,'$.language')='en' AND json_extract(payload,'$.reference')=?",ref); zz=json.loads(z)
  head,=heads[name]; assert head['pos']==pos and head['etymology_text'].splitlines()[-1]==formation
  assert h(z)==pin and len(zz['slots'])==len(head['senses'])==n
  assert all(v['source'][1]==head['line'] and v['source'][2]==a['slot'] and v['source'][-1]==a.get('id') and v['glosses']==a['glosses'] for v,a in zip(zz['slots'],head['senses'],strict=True))
  if name in ('proclaimer','derider','derisiveness'): assert all(v['status']=='documented_formation_admission_separate' and v['model'] in status.values() for v in zz['slots'])
  edgeproof[name]=dict(source_line=head['line'],source_sha256=head['sha256'],slots=head['senses'],formation=formation,contrast=contrast,independent_witnesses=external,prior_census_sha256=pin,prior_statuses=[v['status'] for v in zz['slots']])
 for m,w in MODELS.items():
  if m not in current:continue
  s,bs=current[m]; assert w==bs[1]
  assert not q(c,f'SELECT 1 FROM {A[0]} where model=?',(m,))
  for t in HOLD:
   hits=q(c,f"SELECT payload FROM {t} WHERE instr(payload,?)>0",('"'+m+'"',))
   if t=='stage643_v181_reconciled_census' and ':clam:' in m:
    (row,),=hits; j=json.loads(row)
    assert h(row)==cfg['census_pins']['proclaimer\tnoun']
    assert [a['model'] for a in j['slots']]==[old,old]
    reviewed=j['slots'][0]['proofs'][0]['all_reviewed_anchors']
    assert sum(a['model']==m for a in reviewed)==1 and row.count('"'+m+'"')==1
   else: assert not hits
  for t in T:
   rr=cell(c,t,'model=?',m);pp=cell(c,P,'rank_table=? AND model=?',t,m);r,p=map(json.loads,(rr,pp))
   r0b=cell(c,t,'model=?',old);p0b=cell(c,P,'rank_table=? AND model=?',t,old);r0,p0=map(json.loads,(r0b,p0b))
   assert cfg['rank_pins'][t][m]==[h(rr),h(pp)] and cfg['rank_pins'][t][old]==[h(r0b),h(p0b)]
   assert p0['recorded_competitors']==cfg['roster'][t]
   assert r['documented_representative']==p['documented_representative']==w and r['frequency_bounds']==list(bs[4:6]) and p['representative_F_lower']==bs[4]>0
   assert all(not x['coverage_complete'] and not x['global_certified'] for x in (r,p))
   assert r['new_or_changed_model_competitor_coverage_requires_recheck'] and r['strict_representative_within_documented_and_recorded_residual_pool'] is None and p['strict_recorded_representative'] is None
   assert r['open_internal_competitors']==r['open_external_competitors']==r['open_prior_competitors']==p['recorded_competitors']==p['unbounded_or_overlapping_recorded_competitors']==[]
   assert r['documented_candidates']==[dict(F=list(bs[4:6]),lexeme=w,typed_frequency=bool(bs[6]),word=ids[s][2])]
   projections.append(dict(rank_table=t,model=m,winner=w,F=list(bs[4:6]),maximum_possible_F=0.0,documented_rival_upper={},exact_scopes={s:ids[s]},
    model_payload_sha256=cfg['model_pins'][m],rank_payload_sha256=h(rr),current_recorded_pool_sha256=h(pp),predecessor=old,
    retained_predecessor_rank_sha256=h(r0b),retained_predecessor_pool_sha256=h(p0b),archive_pins=cfg['archive_sha256'][t],
    owner_history_sha256=cfg['event_hashes'],owner_move_hashes=cfg['move_locks'],
    retained_contrast=[dict(edge=x,**edgeproof[x[1].split('\t')[0]]) for x in p0['recorded_competitors']]))
 return projections,edgeproof
with sqlite3.connect(Path(sys.argv[1]).resolve().as_uri()+'?mode=ro&immutable=1',uri=True) as c:
 c.execute('PRAGMA query_only=ON')
 models=[]; all_edges={}
 for cfg in locks:
  ps,ep=prove(c,cfg);models.extend(ps);all_edges.update(ep)
 assert len(models)==4 and set(MODELS)=={m['model'] for m in models}
 blockers=[
  dict(model='stage643:model:rid:en:latin-pivot:derisio',source=OX,reason='Positive Oxford alternative derives derisive from derision by analogy; entire derisiveness cannot be excluded from this child.',edge=all_edges['derisiveness']),
  dict(model='stage643:model:spec:en:latin-pivot:prospectus',reason='Mining verb prospect is converted from noun prospect < Latin prospectus in source; prospector cannot be excluded.',edge=all_edges['prospector']),
  dict(model='stage643:model:spec:en:latin-pivot:suspicio',reason='Korean technical sense independent printed formation needs exact coined history; prior whole typed comparator not cleared.',edge=all_edges['suspective'])]
 print(json.dumps(dict(models=models,blockers=blockers,global_certified=False,scope="exact owner chronology and positively distinguished recorded edge formations only",frozen_heads_sha256=h(raw0)),ensure_ascii=False,sort_keys=True,indent=2))
