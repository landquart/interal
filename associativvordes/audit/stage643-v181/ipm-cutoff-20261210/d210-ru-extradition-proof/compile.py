"""Read-only proof for the recorded Russian extradition scope."""
import importlib.util,json,hashlib,sys
from pathlib import Path
here=Path(__file__).resolve().parent
def sha(data): return hashlib.sha256(data).hexdigest()
dep=here.parent/'d204-verified-empty-successors'/'compile.py'
assert sha(dep.read_bytes())=='7c8c7a444f95bda49f78fd7060f0b2aa3e5d20cf418d92184270d4bd932f7c3a'
spec=importlib.util.spec_from_file_location('d204',dep); d=importlib.util.module_from_spec(spec); spec.loader.exec_module(d)
cfgraw=(here/'owner-lock.json').read_bytes()
assert sha(cfgraw)=='1e8d8e0a041fa22ba44a7cb7ca282371d55262e79d9867e8334e68577b817fd6'
cfg=json.loads(cfgraw)
old='stage643:model:da:ru:prefix:across:trans'; mid='stage643:model:da:ru:documented-postroot:traditio'; child='stage643:model:da:ru:documented-postroot:extradition'
s0='et11:membership:3462';s1='et11:membership:3463';w='et11:lexeme:3463'; F=15.761992492182257
db=d.ro(sys.argv[1]); db.execute('pragma query_only=ON')
route,ident,move=d.event(db,old,cfg); sup=d.supersede(db,cfg,route,ident,move);live=d.route_current(db,old,cfg,route,ident)
assert route=={s0:mid,s1:child} and live[s0]==(75.37452606747051,75.37452606747051,1) and live[s1]==(F,F,1)
for t in d.HOLD:
 for m in (old,mid,child):
  assert not d.q(db,f"SELECT 1 FROM {t} WHERE instr(payload,?)>0 LIMIT 1",('"'+m+'"',))
assert not d.q(db,'SELECT 1 FROM suspended_experimental_binding WHERE model_id IN (?,?)',(mid,child))
assert not d.q(db,f'SELECT 1 FROM {d.A[0]} WHERE model IN (?,?)',(mid,child))
for m,s in ((mid,s0),(child,s1)):
 assert d.q(db,'SELECT membership_id FROM binding WHERE model_id=?',(m,))==[(s,)]
models=[]
cm=d.cell(db,'model','id=?',(child,)); cp=json.loads(cm)
assert d.h(cm)=='d05c2a915997163a2c909d787f8a147c1ee9f8b1a29998cde8e302bb1c5dde7c'
assert cp['historical_superseded_models']==[mid] and cp['unassigned_intake_competitors']==[] and cp['conditional_representative'] is None
assert cp['candidates']==[dict(F=[F,F],exact_lexeme_frequency=True,lexeme=w,scopes=[s1],senses=[ident[s1][1]],word=ident[s1][2])]
for t in d.T:
 rr=d.cell(db,t,'model=?',(child,)); pp=d.cell(db,d.POOL,'rank_table=? AND model=?',(t,child)); r,p=map(json.loads,(rr,pp))
 assert (d.h(rr),d.h(pp))==('8c10d8b9709ff5a5493f8fec4f23fb807ff6c7e9f23884742da189a24ed475e7','31a0ab8f78bbb021794169d6409b2011f7759e688bb0da68cff928f6ad5dd9eb')
 assert d.stable_open_rank(r,p) and r[d.FLAG] and r[d.STRICT] is None and p['status']=='coverage_recheck_required' and p['strict_recorded_representative'] is None
 assert all(not x['coverage_complete'] and not x['global_certified'] for x in (r,p))
 assert r['documented_representative']==p['documented_representative']==w and r['frequency_bounds']==[F,F]
 assert r['documented_candidates']==[dict(F=[F,F],lexeme=w,typed_frequency=True,word=ident[s1][2])]
 rr0=d.cell(db,t,'model=?',(mid,)); pp0=d.cell(db,d.POOL,'rank_table=? AND model=?',(t,mid)); r0,p0=map(json.loads,(rr0,pp0))
 assert (d.h(rr0),d.h(pp0))==('c169d7bb5c9ea9729524a853d6a629746619212a338a83dd30421b77aa38d452','d5e92bfecbbe8aa4d9a13172cf39941496697a02d58bf72e15f4f2a9504ce96b')
 assert d.stable_open_rank(r0,p0) and r0[d.STRICT]==p0['strict_recorded_representative']==ident[s0][0]
 models.append(dict(rank_table=t,model=child,winner=w,F=[F,F],maximum_possible_F=0.0,documented_rival_upper={},exact_scopes={s1:ident[s1]},model_payload_sha256=d.h(cm),rank_payload_sha256=d.h(rr),current_recorded_pool_sha256=d.h(pp),predecessor=old,immediate_predecessor=mid,immediate_predecessor_rank_sha256=d.h(rr0),immediate_predecessor_pool_sha256=d.h(pp0),routed_out_scopes={s0:dict(destination=mid,identity=ident[s0],F=list(live[s0][:2]),comparison=False)},archive_pins=cfg['archive_sha256'][t],owner_history_sha256=cfg['history_sha256'],owner_move_hashes={s:d.h(x) for s,x in sorted(move.items())},owner_supersessions=sup))
print(json.dumps(dict(models=models,global_certified=False,scope="exact owner scope and three pinned predecessor archives per rank projection; not global coverage"),ensure_ascii=False,sort_keys=True,indent=2))
