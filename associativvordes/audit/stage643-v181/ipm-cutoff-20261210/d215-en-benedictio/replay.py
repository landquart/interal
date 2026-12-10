"""Reuse the protected exact-scope proof for indict without re-opening its alternatives."""
import hashlib,json,sqlite3,sys
from pathlib import Path
C='stage643:model:dic:en:latin-pivot:benedictio'; P='stage643:model:dic:en:prefix:well:bene'
I='et11:membership:3655'; M='et11:membership:3663'; W='et11:lexeme:3663'; F=6.5795725018307465
E=['internal',I,18.166713012646404,18.166713012646404]
T=('stage643_model_rank','stage643_working_rank')
A=('stage643_original_cap_model_disposition','stage643_shared_head_disposition','stage643_extended_POS_disposition')
H=(
 ('6ee584c34ccc0a7f055b22441b82eeee8738aca32589eff3a5ec35c0aca33b21','0dae6a8f7edb6b2c700737a99846b08b9384cf050654823d663bf44cb3a3b4a5','b24bbd054f99b9889e7b06538dd5649a41106b260d62f64e4fe3149a6d4c5394'),
 ('9163cbc97591637f23797a2a043eaa078a597cf3442cd103e5fd66d6d8f7ef1e','d1091a3e85eb8a5400ec127591642bec989e0faa22e39b014e11e602dbacfb34','297ee0fdcc00fac2ede7737139b9e2f2d86337a3664f2a1ad70e673e7f234980'))
POOL='stage643_current_recorded_pool'
def h(p):return hashlib.sha256(p.encode()).hexdigest()
def ck(v,s):
 if not v:raise ValueError(s)
def ro(f): return sqlite3.connect(Path(f).resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def record(c,t,wh,args,expect=None):
 x,=c.execute(f'select payload from {t} where {wh}',args).fetchall()
 if expect:ck(h(x[0])==expect,f'{t}: exact evidence changed')
 return json.loads(x[0])
def compile(c):
 event=record(c,'stage643_owner_postroot_batch_model_split_history','legacy_model=? and revision=157',(P,),
             '2ec2df68765a200a169f3d58c09764d0d8ef32014bdff856f09eab07e95c8bae')
 route=record(c,'stage643_owner_postroot_batch_scope_route_history','scope=? and revision=157',(M,),
             '44a7023d049bea258559fb90b76b341b969f05671ad0a75e75c653a4c716121d')
 ck(event['authority']=='user_direct_correction' and event['exact_scope_routing']=={M:C} and
    not event['legacy_model_survives'] and route['exact_owner_row']['new_model']==C,'owner route')
 rev=record(c,'stage643_v38_protected_original_historical_study','scope=?',(I,),
            '168616ca4cb0f2751c83c61c3b8c585dd4ad5ab9e724bd8d8bdc64db0f8d0d76')
 v=record(c,'direct_model_review','scope=?',(I,),'2665b3a0b120385a6e4fefe59b7503715706f25ff451b396229d862dd869696d')
 alternatives=set(v['retained_model_choices'])
 ck(v['protected'] and alternatives=={'stage643:model:dic:en:latin-pivot:dicto','counterfactual:en:dic:latin-pivot:indico'}
    and set(rev['prior_model_hypotheses_retained'])==alternatives and rev['classification']=='protected_directional_conflict_remains',
    'protected alternatives changed')
 ck(c.execute('select membership_id from binding where model_id=?',(C,)).fetchall()==[(M,)],'live roster')
 rows=[]
 for t,pins in zip(T,H):
  for a,ah in zip(A,pins):
   ar=record(c,a,'rank_table=? and model=?',(t,P),ah)
   ck(ar['recorded_competitors']==[E],'new archived comparator')
  dis=record(c,'stage643_v8_exact_scope_rank_pruning','rank_table=? and model=? and scope=?',(t,P,I),
       '257f5892d8a1da12020252c7a769b0fdb3f7766836264422b7faf9511859d40a')
  ck(dis['previous_exact_edge']==E and dis['new_status']=='unique_in_documented_and_current_recorded_pool','historic edge was not reconciled')
  orig_r,orig_p=map(json.loads,event['original_rank'][t])
  ck(orig_r['documented_candidates']==[{'lexeme':W,'word':'benediction','typed_frequency':True,'F':[F,F]}] and
    orig_p['recorded_competitors']==[],'original split has additional live comparator')
  r=record(c,t,'model=?',(C,),'f48af7017573a9903b3b1fee6380a21e3b3dc58b060c5aba4b88d1960c400297')
  p=record(c,POOL,'rank_table=? and model=?',(t,C),'2edded3eaebbe14862ad85bbc6272288f60119f71c97d06a82cbe669d46e387f')
  ck(r['documented_representative']==p['documented_representative']==W and r['frequency_bounds']==[F,F]
     and p['recorded_competitors']==[] and r['new_or_changed_model_competitor_coverage_requires_recheck']
     and not r['global_certified'] and not p['global_certified'],'current proof gate altered')
  rows.append(dict(rank_table=t,model=C,winner=W,F=[F,F],maximum_possible_F=None,
      archived_internal_edge_retained=E,protected_alternatives=sorted(alternatives),archive_pins=dict(zip(A,pins)),
      source_scope=M,v8_proven_reconciliation=True))
 return dict(models=rows,scope='recorded only; exact historic indict remains protected under both branches, neither is bene nor benedictio',
      global_certified=False,no_membership_or_frequency_mutations=True)
if __name__=='__main__':
 with ro(sys.argv[1]) as c:
  print(json.dumps(compile(c),sort_keys=True,indent=2,ensure_ascii=False))
