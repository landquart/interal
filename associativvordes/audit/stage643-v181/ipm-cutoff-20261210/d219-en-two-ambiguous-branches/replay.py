"""Reconcile disrupter with the exact current owner split; keep other uncertain branches open."""
import hashlib,json,sqlite3,sys
from pathlib import Path
C='stage643:model:rup:en:latin-pivot:disruptio'; P='stage643:model:rup:en:prefix:apart:dis'
S0='et11:membership:10066'; S1='et11:membership:10067'; W='et11:lexeme:10067';F=33.37495737935958
E=[['external','disrupter\tnoun',35.2797068787826,35.2797068787826],['external','disruptive\tadj',21.049809903729056,21.049809903729056]]
T=('stage643_model_rank','stage643_working_rank')
A=('stage643_original_cap_model_disposition','stage643_shared_head_disposition','stage643_extended_POS_disposition','stage643_current_recorded_pool')
H=(
 ('82594a729b417b1f56e3c7af45bee4a2233a28cc06a359b9a20b10f2644ef21c','01271a775fe8f8e6b3c922c44a20f4068cc2327f2d009a93a1e3d986fcf1710a','b8d7569e8c4ae293a1478fefd022ac93b38fe092543a905025bce2d5bc9b586d','631811ca2ed8c560782815d2ea3299d093f3190051a849f70c098c7c4156c53e'),
 ('861d47a9448673a8dcd7cdef2c4f123967e9462743af65f55431d521e3d83cf9','4b51536e625bccc3040b15f00265686ba940b6261909e1b97f9a4bb28c5f0b8e','581e2eaaee9daa9e24ae23f8656edd43e7071b25cd1c2989ec2487f9e491fe93','631811ca2ed8c560782815d2ea3299d093f3190051a849f70c098c7c4156c53e'))
POOL=A[-1]
def h(b):return hashlib.sha256(b if isinstance(b,bytes) else b.encode()).hexdigest()
def ck(v,s):
 if not v:raise ValueError(s)
def ro(f): return sqlite3.connect(Path(f).resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def record(c,t,wh,args,expect=None):
 x,=c.execute(f'select payload from {t} where {wh}',args).fetchall()
 if expect:ck(h(x[0])==expect,f'{t}: exact evidence changed')
 return json.loads(x[0])
def compile(c,raw):
 b=Path(raw).read_bytes();ck(h(b)=='7b215e335673607b5a6933a0fe3641f372526d7d370680d894adeb48438dfc55','pinned complete English edition')
 entries=json.loads(b)['heads']
 z,=entries['disrupter']
 ck(z['pos']=='noun' and len(z['senses'])==2 and z['etymology_text']=='From disrupt + -er.','exact derived head and all slots')
 for word,model,mid in (('disrupt',P,S0),('disruption',C,S1)):
  v=record(c,'membership','id=?',(mid,));ck(v['word']==word and v['documented_model']==model,'exact scope owner route')
 e=record(c,'stage643_owner_postroot_batch_model_split_history','legacy_model=? and revision=128',(P,),
             'e46c9373bba887b7080713f6c01792ebb582411b65ed9d6be300f9699898ddbd')
 route=record(c,'stage643_owner_postroot_batch_scope_route_history','scope=? and revision=128',(S1,),
             '41f4acd0aeff1ca8cfbc4417b8917002a0535188ee6fb013fccd0a81b49324cf')
 ck(e['authority']=='user_direct_correction' and e['exact_scope_routing']=={S0:P,S1:C} and
    e['legacy_model_survives'] and route['exact_owner_row']['new_model']==C,'owner route')
 ck(c.execute('select membership_id from binding where model_id=?',(C,)).fetchall()==[(S1,)],'live roster')
 rows=[]
 for t,pins in zip(T,H):
  for a,ah in zip(A,pins):
   ar=record(c,a,'rank_table=? and model=?',(t,P),ah)
   ck(ar['recorded_competitors']==E,'new archived comparator')
  old_r,old_p=map(json.loads,e['original_rank'][t])
  ck(old_p['recorded_competitors']==E,'original comparator pool changed')
  v=record(c,t,'model=?',(C,),'dee2a81cc2acfacee457901f2bfbf5b5689fbdf046e5e6de6c8367846f828956')
  p=record(c,POOL,'rank_table=? and model=?',(t,C),'ad61b1e94f7a614371731112d9b91997bdc35b15b16238aafafedb2cd8180b2a')
  ck(v['documented_representative']==p['documented_representative']==W and v['frequency_bounds']==[F,F]
     and p['recorded_competitors']==[] and v['new_or_changed_model_competitor_coverage_requires_recheck']
     and not v['global_certified'] and not p['global_certified'],'current proof gate altered')
  rows.append(dict(rank_table=t,model=C,winner=W,F=[F,F],maximum_possible_F=E[1][3],
      parent_retained_comparators=E,archive_pins=dict(zip(A,pins)),source_scope=S1,
      source_identity={'line':z['line'],'sha256':z['sha256'],'slots':[0,1]}))
 return dict(models=rows,scope='recorded only; disrupter directly derives from the owner-routed disrupt, not the current exact disruption scope; no adjudication of their older possible historical link',
      pending_read_only={'remembrancer':'positive same-route source, F cap overlaps; keep','prevalency':'alternatives include praevalentia; keep'},
      global_certified=False,no_membership_or_frequency_mutations=True)
if __name__=='__main__':
 with ro(sys.argv[1]) as c:
  print(json.dumps(compile(c,sys.argv[2]),sort_keys=True,indent=2,ensure_ascii=False))
