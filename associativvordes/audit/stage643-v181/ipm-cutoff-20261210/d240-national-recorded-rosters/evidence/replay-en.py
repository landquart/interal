"""Reopen four exact owner model rosters; read-only, no corpus scans."""
import hashlib,json,sqlite3,sys
from pathlib import Path
p=Path(sys.argv[1]);rk=('stage643_model_rank','stage643_working_rank')
with p.open('rb') as f: identity=hashlib.file_digest(f,'sha256').hexdigest()
if len(sys.argv)>2:
 parent=json.loads(Path(sys.argv[2]).read_text())
 assert parent['physical_sha256']==identity and parent['logical_sha256']=='359129ba5524137c909d873bfba629460362d0774898446b72e6e9185cbfe0aa'
else:
 assert identity=='d9bfd0d8f55918876abec43ffc45a2a8595f3ee454ab4ede249bb3ba94cbb29d'
c=sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
def H(x):return hashlib.sha256(x.encode()).hexdigest()
L='stage643:model:'
R='stage643_owner_postroot_batch_model_split'
A=['stage643_'+i+'_disposition' for i in ('original_cap_model','shared_head','extended_POS','archive_POS','archive_head','locator_POS')]
V='stage643_v181_reconciled_census'
def rows(t,col,w):
 return c.execute(f'SELECT payload FROM "{t}" WHERE "{col}"=?',(w,)).fetchall()
def o(w):
 a=c.execute('SELECT m.id,m.lexeme_id,m.sense_id,b.model_id,m.payload FROM membership m JOIN binding b ON m.id=b.membership_id WHERE m.id=?',('et11:membership:'+w,)).fetchone()
 return {'scope':a[0],'lexeme':a[1],'sense':a[2],'destination':a[3],'current_membership_payload_sha256':H(a[4])}
def S(w,p):
 return c.execute(f'SELECT id,payload FROM "{V}" WHERE json_extract(payload,\'$.reference\')=?',(w+'\t'+p,)).fetchall()
def doc(ref,t,marker,source):
 p,=[p for p, in rows(t,'reference',ref) if marker in p]
 a=json.loads(p);x=a.get('underlying_source',a)
 w,typ=ref.split('\t')
 vals=S(w,typ); assert len(vals)==1
 cid,cp=vals[0];j=json.loads(cp)
 z,=[s for s in j['slots'] if s['source'][1]==source[0] and s['source'][2]==source[1]]
 assert z['source'][0]=='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99'
 return {'table':t,'row_sha256':H(p),'census_id':cid,'census_sha256':H(cp),'exact_frozen_slot':z['source'],'gloss':z['glosses'],
 'frozen_POS_head_slots':[u['source'] for u in j['slots']], 'exact_documented_formation':x.get('national_edge',x.get('literal_formation')),
 'earlier_scope_status_preserved':z['status']}
def named(ref):
 w,typ=ref.split('\t');z,=S(w,typ);id,r=z;j=json.loads(r)
 return {'census_id':id,'census_sha256':H(r),'exact_frozen_slots':[dict(ident=x['source'],reading=x['glosses'],status=x['status']) for x in j['slots']]}
VEN={}
def vd(w,p,t,key,line,branch):
 ref=w+'\t'+p; return ref,{**doc(ref,t,key,(line,0)),'positive_other_event':branch,'original_admission_preserved':True}
T63='stage643_v63_exact_specialist_and_gap_cohorts';T44='stage643_v44_exact_disambiguated_historical_parent_scopes';TNC='stage643_national_competitor_evidence'
VEN=dict([
 vd('adventitiously','adv',T44,'From adventitious + -ly.',52895,'Latin adventitius through adventitious; not French avenue'),
 vd('adventitiousness','noun',TNC,'From adventitious + -ness.',52896,'Latin adventitius through adventitious; not French avenue'),
 vd('adventual','adj',T63,'From Advent + -ual.',292978,'liturgical Advent (either native derivation or Latin Adventus line), not avenue'),
 vd('adventuredom','noun',T63,'From adventure + -dom.',1223029,'adventure fiction + -dom; not avenue, no transfer of the earlier approved adventure sense'),
 vd('adventuristic','adj',T63,'From adventure + -istic.',682386,'adventure/aggressive risk adventurism; not avenue, no admission transfer'),
 vd('microadventure','noun',T63,'From micro- + adventure',1293475,'named short adventure formation; not avenue'),
 vd('misadventurer','noun',TNC,'From misadventure + -er.',303603,'misadventure, owner rerouted to aventure; not avenue')])
for q in VEN.values(): assert len(q['frozen_POS_head_slots'])==1
for sh,dst in {'988':'ven:en:latin-pivot:adventus','989':'ven:en:latin-pivot:adventus','990':'ven:en:french-pivot:aventure','1004':'ven:en:french-pivot:aventure'}.items():assert o(sh)['destination']==L+dst
CASES=[
 ('volu:en:prefix:direction:in','volu:en:prefix:direction:in','12811',93.35242392043425,[None],7,'restore_scoped_recorded_only'),
 ('fin:en:prefix:limit:de','fin:en:latin-pivot:definitio','4209',60.959973628700595,[None,147,165],11,'hold'),
 ('trah:en:prefix:direction:ad','trah:en:latin-pivot:attractio','12142',52.08442815923974,[149],3,'hold'),
 ('ven:en:prefix:direction:ad','ven:en:french-pivot:avenue','991',51.8461739942699,[127,143,157],11,'restore_scoped_recorded_only')]
out=[]
for old0,new0,mid,floor,rr,cnt,st in CASES:
 old,new=L+old0,L+new0
 r={'model':new,'predecessor':old,'status':st,'incumbent':o(mid),'F_lower':floor,'archived_layers':{},'events':[],'projection_rows':[]}
 assert r['incumbent']['destination']==new
 archive0=None
 for t in A:
  vals=dict(c.execute('SELECT rank_table,payload FROM '+t+' WHERE model=?',(old,)));assert set(vals)==set(rk)
  for rank,x in vals.items():
   j=json.loads(x);a=j['recorded_competitors'];assert len(a)==cnt
   if archive0 is None:archive0=a
   assert a==archive0
   r['archived_layers'].setdefault(t,{})[rank]=H(x)
 r['all_exact_archive_edges']=archive0
 ev=[(None,y) for y, in rows(R,'legacy_model',old)]
 ev+=c.execute('SELECT revision,payload FROM '+R+'_history WHERE legacy_model=? ORDER BY revision',(old,)).fetchall()
 assert [x for x,y in ev]==rr
 proofsha={}
 event_latest={}
 for rev,x in ev:
  evj=json.loads(x);assert evj['authority']=='user_direct_correction' and evj['no_historical_membership_or_frequency_mutation'] and not evj['comparator_arrays_copied_to_children']
  for row in evj.get('predecessor_owner_events',[]):
   if row['revision'] in proofsha:assert row['event_sha256']==proofsha[row['revision']]
  proofsha[rev]=H(x)
  event_scopes=evj['exact_scope_routing']; event_latest.update(event_scopes)
  e={'revision':rev,'payload_sha256':H(x),'owner_packet_sha256':evj['packet_sha256'],'exact_scope_routing':event_scopes,'original':{}}
  for rank in rk:
   q1,q2=evj['original_rank'][rank];assert q1 and q2
   a=json.loads(q2)['recorded_competitors']
   assert all(x in archive0 for x in a), (old,rank)
   assert [z for z in archive0 if z[0]=='external']==a, (old,rank)
   e['original'][rank]={'rank_sha256':H(q1),'pool_sha256':H(q2),'edges':a}
  r['events'].append(e)
 assert ['et11:membership:'+mid,new] in [list(v) for v in event_latest.items()]
 r['all_current_exact_owner_destinations']=[o(a.split(':')[-1]) for a in sorted(event_latest)]
 for v in r['all_current_exact_owner_destinations']:assert v['destination']==event_latest[v['scope']]
 for rank in rk:
  raw,=c.execute('SELECT payload FROM stage643_current_recorded_pool WHERE model=? AND rank_table=?',(new,rank)).fetchone()
  d=json.loads(raw);assert d['status']=='coverage_recheck_required' and not d['coverage_complete'] and d['representative_F_lower']==floor and not d['unbounded_or_overlapping_recorded_competitors']
  assert d['documented_representative']==r['incumbent']['lexeme']
  rp,=c.execute('SELECT payload FROM "'+rank+'" WHERE model=?',(new,)).fetchone()
  q=json.loads(rp);assert q['new_or_changed_model_competitor_coverage_requires_recheck'] and not q['global_certified'] and len(q['documented_candidates'])==1
  assert q['documented_candidates'][0]['F']==[floor,floor]
  assert all(float(row[-1])<floor for row in d['recorded_competitors'])
  assert all(row in archive0 for row in d['recorded_competitors'])
  r['projection_rows'].append(dict(rank_table=rank,rank_sha256=H(rp),pool_sha256=H(raw),model=new,representative=r['incumbent']['lexeme'],F_lower=floor,recorded_competitors_unchanged=d['recorded_competitors']))
 if new0.startswith('volu'):
  assert all(z[-1]<floor for z in archive0)
  r['maximum_archived_effective_F']=max(z[-1] for z in archive0)
  assert o('12812')['destination']==L+'volu:en:latin-pivot:involutio'
 if new0.startswith('ven'):
  assert {z[1] for z in archive0 if z[-1]>=floor}==set(VEN)
  r['positive_exact_first_event_contrasts']=VEN
  r['already_strictly_dominated_without_scope_transfer']=[z for z in archive0 if z[-1]<floor]
 if new0.startswith('fin'):
  e=doc('definitionless\tadj','stage643_v96_exact_fin_success_natura_and_cursus','primitive (that is, definitionless) term',(319305,0))
  assert len(e['frozen_POS_head_slots'])==2
  r['blocker']={**e,'archived_comparator':[z for z in archive0 if z[1]=='definitionless\tadj'][0],
                'reason':'Approved definition source route supports definition + -less in the exact explanatory reading; sibling placement or second reading cannot disqualify it; no strict F cap.'}
 if new0.startswith('trah'):
  r['blocker']={**named('chemoattraction\tnoun'),'archived_comparator':[z for z in archive0 if z[1]=='chemoattraction\tnoun'][0],
                'reason':'The source defines action of a chemoattractant. Exact path to/from the noun attraction is unresolved; surviving predecessor placement does not establish a different first event. No strict F cap.'}
 out.append(r)
print(json.dumps({'schema':'stage643-d239-four-en-exact-owner-rosters/1','D239':identity,'models':out,'proposed_rank_only_rows':[a for x in out if x['status']=='restore_scoped_recorded_only' for a in x['projection_rows']],'global_certified':False,'coverage_complete':False,'DB_writes':0},ensure_ascii=False,indent=2,sort_keys=True))
