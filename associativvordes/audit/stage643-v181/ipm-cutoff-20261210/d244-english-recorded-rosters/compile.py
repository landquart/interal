"""Reconcile four exact English archived competitions and retain all source/membership decisions."""
import argparse,decimal,hashlib,json,math,sqlite3
from pathlib import Path
D=decimal.Decimal; UP=decimal.ROUND_CEILING
E=Path(__file__).resolve().parent/'evidence'
RANKS=('stage643_model_rank','stage643_working_rank')
O='stage643_owner_postroot_batch_model_split_history'
A='stage643_original_cap_model_disposition'
POOL='stage643_current_recorded_pool'
CE='stage643_v181_reconciled_census'
K='en/bnc-clean2.lemmatized_spacy_ipm6.json'
def H(s):return hashlib.sha256(s.encode()).hexdigest()
def load(p):return json.loads(p.read_bytes())
def J(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def ck(x,m='exact proof gate'):
 if not x:raise ValueError(m)
def run(base,bnc_ap):
 C=sqlite3.connect(base.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
 def rlock(t,where,args):
  s,=C.execute(f'SELECT payload FROM {t} WHERE {where}',args).fetchone()
  return json.loads(s),[t,where,list(args),H(s)]
 def live(t,m):
  r,l=rlock(t,'model=?',(m,));q,z=rlock(POOL,'rank_table=? AND model=?',(t,m))
  w=q['documented_representative'];d,=(x for x in r['documented_candidates'] if x['lexeme']==w);f=q['representative_F_lower']
  ck(q['status']=='coverage_recheck_required' and not q['unbounded_or_overlapping_recorded_competitors'] and d['typed_frequency'] and d['F'][0]==f)
  ck(all(x['F'][1]<f for x in r['documented_candidates'] if x['lexeme']!=w))
  return dict(rank_table=t,model=m,winner=w,F=d['F'],live_rank_sha256=l[-1],live_q_sha256=z[-1],live_edges=q['recorded_competitors'],
    recorded_only=True,coverage_complete=False,global_certified=False)
 def push(a,c,l,p):
  ck(0<=c<a['F'][0],'strict worst possible archived bound')
  out.append({**a,'maximum_possible_F':c,'archive_locks':l,'proof':p})
 def role(ref,lookup):
  i,s=C.execute(f"SELECT id,payload FROM {CE} WHERE json_extract(payload,'$.language')='en' AND json_extract(payload,'$.reference')=?", (ref,)).fetchone()
  rt=json.loads(s)
  ck(not rt['supplementary_slots'], 'do not omit additional exact slots')
  src=[]
  for x in rt['slots']:
   l=x['source']; row=lookup.get(l[1])
   if row is None:continue
   ck(row['sha256']==l[3] and row['pos']==ref.split('\t')[-1])
   src.append(dict(source=l,gloss=x['glosses'],status_preserved=x['status'],etymology=row['etymology_text']))
  return rt,[CE,'id=?',[i],H(s)],src
 x=load(E/'owners.json');c=load(E/'three/bnc.json')
 raw=bnc_ap.read_bytes()
 ck(hashlib.sha256(raw).hexdigest()=='2691268ec8a894bbcd6409a71a042e6ae5341b0f775272b321f47d69c4a49d1f')
 ft=load(E/'three/retrodict.json');ck(ft['line']==137245 and not ft['aliases'] and all('retrodict' in z.casefold().replace('-','') for z in ft['forms']),'frozen complete observed retrodict spelling forms')
 rat=c['retrodict'];ck(rat.get('retrodict')==1 and sum(rat.values())==2,'positive conservative native BNC shell')
 hits=[(i,w,v) for i,a in json.loads(raw).items() for w,v in a.items() if 'retrodict' in w.casefold().replace('-','')]
 n=(D(sum(rat.values()))*1000000/95796123+sum(D(str(x[2])) for x in hits)).quantize(D('.000001'),rounding=UP)
 up=(100+100*math.log1p(float(n))/math.log(301))/3
 out=[]
 for p in x['models']:
  m=p['model'];old=p['predecessor'];rev=p['owner_revision']
  if not m.endswith(('ejectio','praedictio')):continue
  for v in p['rank_rows']:
   t=v['rank_table'];a=live(t,m)
   ck(a['live_rank_sha256']==v['live_rank_sha256'] and a['live_q_sha256']==v['live_q_sha256'] and a['winner']==v['winner'])
   ep,lo=rlock(O,'revision=? AND legacy_model=?',(rev,old))
   ck(lo[-1]==v['owner_event_sha256'])
   locks=[lo]
   for table,sha in v['archived_ranks']:
    aa,ll=rlock(table,'rank_table=? AND model=?',(t,old));ck(ll[-1]==sha);locks.append(ll)
   alter=p['other_documented_branches'];over={e[1] for e in p['all_exact_archive_edges'] if e[-1]>=a['F'][0]}
   ck(over==set(alter)|({'retrodict\tverb'} if m.endswith('praedictio') else set()),'complete archived routes')
   for k,q in sorted(alter.items()):
    info,zz=rlock(CE,'id=?',(q['census'],));ck(zz[-1]==q['sha256']);locks.append(zz)
   before=[z[-1] for z in p['all_exact_archive_edges'] if z[1] not in over]
   proof=dict(archived_edges=p['all_exact_archive_edges'],distinct_recorded_routes=alter)
   if m.endswith('praedictio'):
    pending=p['pending']; rt,h=rlock(CE,'id=?',(pending['census_id'],));ck(h[-1]==pending['census_sha256'] and len(rt['slots'])==1 and not rt['supplementary_slots'] and rt['slots'][0]['source'][3]==ft['sha256'])
    ck(float(n)<pending['sole_BNC_or_web_upper_strict_IPM'] and up<a['F'][0])
    locks.append(h);before.append(up)
    proof.update(retrodict_admission_unchanged=True,positive_bnc_exact_count=1,native_overinclusive=rat,
      proposed_rank_only_BNC_upper=float(n),held_UK_unknown=True,approved_hits=hits)
   push(a,max(before+[e[-1] for e in a['live_edges']]+[0]),locks,proof)
 # Preserve exact historical owner splits, and positively resolve other-wordformation routes rather than dropping absent edges.
 more={
  'stage643:model:labor:en:latin-pivot:elaboratio':('stage643:model:labor:en:prefix:out:ex',159,'stage643:model:labor:en:latin-pivot:elaboratus', '5816',
   {'elaborateness\tnoun':['From elaborate + -ness.'],'unelaborate\tadj':['From un- + elaborate.'],'inelaborate\tadj':['from in- + elaborate, from Latin ēlabōrātus.']}),
  'stage643:model:ten:en:latin-pivot:detentio':('stage643:model:ten:en:prefix:away:de',126,'stage643:model:ten:en:prefix:away:de','11756',
   {'detainee\tnoun':['From detain + -ee.'],'detainment\tnoun':['From detain + -ment.'],'detainer\tnoun':['From detain + -er','Borrowed from Anglo-Norman detener']})
 }
 look={o['line']:o for k in ('dict.json','dict2.json') for o in load(E/'three'/k)}
 for m,(old,rev,alt,base_id,gates) in more.items():
  event,lk=rlock(O,'revision=? AND legacy_model=?',(rev,old));ck(event['authority']=='user_direct_correction' and event['no_historical_membership_or_frequency_mutation'])
  ck(event['exact_scope_routing']['et11:membership:'+base_id]==alt)
  ck(C.execute('SELECT model_id FROM binding WHERE membership_id=?',('et11:membership:'+base_id,)).fetchone()==(alt,))
  locks=[lk]; rs={}
  for ref,pieces in gates.items():
   r,h,ss=role(ref,look);ck(len(ss)==len(r['slots']) and ss)
   ck(all(any(x in y['etymology'] for x in pieces) for y in ss),'known positive earliest formative')
   if ref=='detainer\tnoun':ck(len(ss)==2 and any('Anglo-Norman detener' in z['etymology'] for z in ss) and any('agent noun suffix' in z['etymology'] for z in ss))
   if ref=='inelaborate\tadj':ck('Latin ēlabōrātus' in ss[0]['etymology'])
   locks.append(h);rs[ref]=ss
  for t in RANKS:
   a=live(t,m)
   ore=[json.loads(y) for y in event['original_rank'][t]]
   arcs=[rlock(k,'rank_table=? AND model=?',(t,old)) for k in ('stage643_original_cap_model_disposition','stage643_archive_head_disposition','stage643_archive_POS_disposition')]
   old_edges=ore[1]['recorded_competitors'];ck(all(x['recorded_competitors']==old_edges for x,_ in arcs),'owner and exact old archive roster equality')
   ck({e[1] for e in old_edges if e[-1]>=a['F'][0]}==set(gates),'all mathematically competitive archive refs present and positively distinct')
   ck(all(neo in old_edges for neo in a['live_edges']),'no unproved new live comparator')
   live_scopes={k for k, in C.execute('SELECT membership_id FROM binding WHERE model_id=?',(m,))}
   ck(live_scopes=={s for s,c in event['exact_scope_routing'].items() if c==m},'every present scope on exact owner split')
   u=max([q[-1] for q in old_edges if q[1] not in gates]+[q[-1] for q in a['live_edges']]+[0])
   push(a,u,locks+[h for _,h in arcs],dict(archived_recorded=old_edges,exact_alternative_first_events=rs,
     other_scope_admissions_preserved=True))
 ck(len(out)==8)
 return dict(records=sorted(out,key=lambda a:(a['rank_table'],a['model'])),global_certified=False)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('base','bnc_approved'):p.add_argument(k,type=Path)
 a=p.parse_args();print(J(run(a.base,a.bnc_approved)))
