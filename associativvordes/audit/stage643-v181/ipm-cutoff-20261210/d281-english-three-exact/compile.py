"""One strict numerical envelope and two exact sibling-carrier guards."""
import hashlib,json,sqlite3,sys,subprocess
from pathlib import Path
src=Path(sys.argv[1]);b=Path(sys.argv[2]);d=Path(__file__).parent
db=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
Q='stage643_current_recorded_pool';O='stage643_owner_postroot_batch_model_split_history';C='stage643_v181_reconciled_census';qs='rank_table=? AND model=?'
def get(t,w,args):
 x,=db.execute('SELECT payload FROM '+t+' WHERE '+w,args).fetchone()
 return json.loads(x),hashlib.sha256(x.encode()).hexdigest()
def lock(t,w,args,h=None):
 sha=get(t,w,args)[1]
 if h is not None:assert h==sha
 return [t,w,list(args),sha]
def replay(p,*args):
 return json.loads(subprocess.check_output([sys.executable,str(p),str(src),*map(str,args)]))
def row(t,m,w,f,cap,live,rh,ph,locks,e,detail):
 assert cap < f[0] and e in live
 g=dict(detail,original_F_upper_not_a_zero=e[-1],original_edge_preserved=e,exact_experimental_comparison_only=True,no_scope_removed_or_admitted=True)
 return dict(rank_table=t,model=m,winner=w,F=f,live_rank_sha256=rh,live_q_sha256=ph,maximum_possible_F=cap,
     live_edges=live,held_edges=[e],new_edges=[z for z in live if z!=e],archive_locks=locks,recorded_only=True,coverage_complete=False,
     global_certified=False,structural_rank_only_guards=[g],proof=detail)
p=d/'evidence'/'parent'
rows=replay(p/'replay.py',p,b)['records'];assert len(rows)==2
p=d/'evidence'/'dic'
a=replay(p/'replay.py',p/'dictionary.json')
assert a['strict_all_recorded'] and not a['membership_changes'] and not a['source_interval_changes']
m=a['model'];w=a['documented_representative'];floor=a['documented_floor']
for t,k in sorted(a['scans'].items()):
 locks=[lock('stage643_'+tb+'_disposition',qs,(t,m),sha) for tb,sha in k['archive_pins'].items()]
 locks.extend(lock(O,'legacy_model=? AND revision=?',(m,int(n)),z[0]) for n,z in k['all_owner_events'].items())
 locks.extend(lock('membership','id=?',(i,),z['payload_SHA']) for i,z in a['owner_memberships'].items())
 locks.extend(lock(C,'id=?',(z['census'],),z['census_SHA']) for z in a['exact_immutable_comparator_routes'].values())
 live=k['active_overlap'];e,=live
 cap=max(z[-1] for z in k['all_archived'] if z[1] not in a['exact_immutable_comparator_routes'])
 rows.append(row(t,m,w,[floor,floor],cap,live,k['live_rank_SHA'],k['live_pool_SHA'],locks,e,
   dict(archived_roster=k['all_archived'],exact_nominal_contrasts=a['exact_immutable_comparator_routes'],admission_remains_open=True)))
m='stage643:model:fac:en:prefix:under:sub';child='stage643:model:fac:en:latin-pivot:sufficiens'
hist,h=get(O,'legacy_model=? AND revision=?',(m,127))
assert hist['authority']=='user_direct_correction' and hist['exact_scope_routing']=={'et11:membership:1160':child,'et11:membership:1172':m}
aa={(x['word'],x['pos']):x for x in json.loads((d/'evidence'/'fac.json').read_bytes())}
assert all('Latin sufficiēns' in aa['sufficient',pos]['etymology_text'] for pos in ('adj','det'))
v={};l0=[lock(O,'legacy_model=? AND revision=?',(m,127),h)]
for word,pos,et in [('sufficiently','adv','From sufficient + -ly.'),('unsufficient','adj','From un- + sufficient.')]:
 z=aa[word,pos];assert z['etymology_text'].splitlines()[-1]==et
 wh="json_extract(payload,'$.language')='en' AND json_extract(payload,'$.family')='et11:family:fac' AND json_extract(payload,'$.reference')=?"
 ref=word+'\t'+pos
 ce,h=get(C,wh,(ref,));l0.append(lock(C,wh,(ref,),h))
 assert ce['source_articles']==1 and not ce['supplementary_slots']
 for ix,(p,q) in enumerate(zip(ce['slots'],z['senses'],strict=True)):
  assert not p['holds'] and p['source'][1:]==[z['line'],ix,z['sha256'],q['id']] and p['glosses']==q['glosses']
  assert p['status']=='undecided' or p['model']==child
 v[ref]=dict(native_article=z['sha256'],exact_sources=ce['slots'],explicit_carrier=et,no_sense_or_membership_edit=True)
for t in ('stage643_model_rank','stage643_working_rank'):
 p,ph=get(Q,qs,(t,m));r,rh=get(t,'model=?',(m,));c,h=get(Q,qs,(t,child));l=l0+[lock(Q,qs,(t,child),h)]
 inc,=r['documented_candidates'];w=inc['lexeme'];f=inc['F'];assert w=='et11:lexeme:1172' and f[0]==30.780039798664838
 old=json.loads(hist['original_rank'][t][1])['recorded_competitors']
 assert set(v)=={z[1] for z in old} and {x[1] for x in c['recorded_competitors']}=={'unsufficient\tadj'}
 for a in ('original_cap_model','shared_head','extended_POS','archive_POS','archive_head','locator_POS'):
  tb='stage643_'+a+'_disposition'
  rr,h=get(tb,qs,(t,m));assert rr['recorded_competitors']==old;l.append(lock(tb,qs,(t,m),h))
 live=p['recorded_competitors'];e,=live;assert e[1]=='sufficiently\tadv' and p['unbounded_or_overlapping_recorded_competitors']==live
 rows.append(row(t,m,w,f,0.0,live,rh,ph,l,e,dict(whole_exact_carrier_evidence=v,historical_roster=old,
     early_french_and_latin_participial_donor='https://www.ahdictionary.com/word/search.html?q=sufficient',
     no_semantic_admission_or_historical_numeric_zero=True)))
assert len(rows)==6
rows.extend(replay((d/'evidence'/'parent') / "commotion.py",(d/'evidence'/'parent'),b)["records"])
assert len(rows)==8
p=d/'evidence'/'two';g=replay(p/'replay.py',p,b)
olds={'praefectus':'stage643:model:fac:en:prefix:before:prae','numerabilis':'stage643:model:numer:en:prefix:negative:in'}
assert g['archive_preserved'] and not g['global_certified'] and not g['membership_changes'] and not g['source_interval_changes']
for model,j in sorted(g['models'].items()):
 old=olds[model.split(':')[-1]];w=f"et11:lexeme:{j['scoped_incumbent']}"
 for t,rr in sorted(j['ranks'].items()):
  assert rr['strict'];rh,ph=rr['live']
  pp,h0=get(Q,qs,(t,model));r,h=get(t,'model=?',(model,));assert (h, h0)==(rh,ph)
  live=pp['recorded_competitors'];edge,=live
  cc,=[v for v in r['documented_candidates'] if v['lexeme']==w]
  assert live==rr['full_original_roster']==pp['unbounded_or_overlapping_recorded_competitors']
  e=rr['range_proofs'][edge[1]];cap=float(e['arithmetic']['F'])
  assert cc['typed_frequency'] and cap<cc['F'][0]==j['floor']
  l=[lock('stage643_'+tab+'_disposition',qs,(t,old),sha) for tab,sha in rr['archive'].items()]
  l.extend(lock(O,'legacy_model=? AND revision=?',(old,rev),sha) for rev,sha in j['owner_pins'])
  l.extend([lock('membership','id=?',(f"et11:membership:{j['scoped_incumbent']}",),j['owner_member_SHA']),
            lock(C,'id=?',(e['census']['key'],),e['census']['SHA'])])
  rows.append(dict(rank_table=t,model=model,winner=w,F=cc['F'],live_rank_sha256=rh,live_q_sha256=ph,
       maximum_possible_F=cap,live_edges=live,held_edges=live,new_edges=[edge[:3]+[cap]],archive_locks=l,
       recorded_only=True,coverage_complete=False,global_certified=False,proof=e))
assert len(rows)==12
print(json.dumps(dict(records=sorted(rows,key=lambda a:(a['rank_table'],a['model'])),recorded_only=True),ensure_ascii=False,sort_keys=True,indent=2))
