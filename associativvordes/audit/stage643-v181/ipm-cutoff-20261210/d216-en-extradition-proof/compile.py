"""Read-only recorded EN extradition winner. All historically compared heads traced."""
import hashlib,json,sys
from pathlib import Path
import base_compile as b
here=Path(__file__).resolve().parent
assert b.h((here/'base_compile.py').read_text())=='7c8c7a444f95bda49f78fd7060f0b2aa3e5d20cf418d92184270d4bd932f7c3a'
lock=(here/'owner-lock.json').read_text()
assert b.h(lock)=='7dcd8df57145e35c02664728078d5ed768970b43b9d608814834bb461a8f7853'
cfg=json.loads(lock)
old='stage643:model:da:en:prefix:across:trans';mid='stage643:model:da:en:latin-pivot:traditio';child='stage643:model:da:en:french-pivot:extradition'
s0='et11:membership:3406'; s1='stage64:confirmed-membership:ff87410ce3918c70662b1f25e02db52b5558e2fbfdcce08a1fd9ca851715a950'
w='et11:lexeme:3407';F=20.308392626161496
TRAY_COMPOUNDS={'dishtray':'dish + tray','e-tray':'e- + tray','eggtray':'egg + tray','spoontray':'spoon + tray','tasktray':'task + tray','traybake':'tray + bake','traybaked':'tray + baked','traybody':'tray + body','traycase':'tray + case','traycloth':'tray + cloth','trayline':'tray + line','waste tray':'waste + tray'}
TRAD={'traditional':'tradition + -al','traditionary':'tradition + -ary','traditionate':'tradition + -ate','traditionbound':'tradition + bound','traditionist':'tradition + -ist'}
SPECIAL={'tradent':'From Latin trādō + -ent.','treason':'from Old French traïson'}
expect={*TRAY_COMPOUNDS,*TRAD,*SPECIAL,'tray'}
src=Path(sys.argv[2]).read_text()
assert b.h(src)=='2bb12301843b482e0aede28b52aa2122a86ff7d869c0d259bceea51a58cab05d'
raw=json.loads(src); heads=raw['heads']
assert raw['line_count']==1499161 and set(heads)=={*expect,'extradition','tradition','trey','tracy'}
assert all(len(heads[w])==(2 if w in {'traditional','traditionary'} else 1) and all(needle in x['etymology_text'] and len(x['senses'])>0 for x in heads[w]) for w,needle in (TRAY_COMPOUNDS|TRAD|SPECIAL).items())
assert heads['extradition'][0]['etymology_text']=='From French extradition, itself from Latin ex- + traditio.'
assert all('from Latin trāditiō' in a['etymology_text'] for a in heads['tradition'])
assert len(heads['tray'])==8
assert {a['line']:a.get('etymology_number') for a in heads['tray']}=={29142: '1', 29143: '1', 29144: '2', 29145: '3', 29146: '4', 29147: '5', 29148: '6', 1091715: None}
t_notes={a['line']:str(a.get('etymology_text','')) for a in heads['tray']}
assert len([s for s in t_notes.values() if 'from Proto-West Germanic *trauwi' in s])==2
assert len([s for s in t_notes.values() if 'from Proto-Germanic *treg' in s])==2
assert len([s for s in t_notes.values() if 'from Old French trair' in s and 'from Latin tradō' in s])==1
assert len([s for s in t_notes.values() if 'Blend of trans + gay' in s])==1
assert sum('third branch' in ' '.join(s.get('glosses',[])) for a in heads['tray'] for s in a['senses'])==1
assert sum('female given name Tracy' in ' '.join(s.get('glosses',[])) for a in heads['tray'] for s in a['senses'])==1
assert any('third' in ' '.join(s.get('glosses',[])) and 'antler' in ' '.join(s.get('glosses',[])) for a in heads['trey'] for s in a['senses'])
assert any(a['pos']=='name' and a.get('etymology_text') for a in heads['tracy'])
for w0 in expect:
 assert all('extradition' not in a.get('etymology_text','').casefold() for a in heads[w0])
notes={w0:'explicit English compound whose documented concrete/technical carrier sense uses the Germanic tray' for w0 in TRAY_COMPOUNDS}
notes.update({w0:'explicit derivative from tradition in the retained owner model; not from the independently lexicalized French ex- model' for w0 in TRAD})
notes.update({'tray':'all eight frozen articles: Germanic vessel and grief pairs, Latin trado through French trair verb, third-antler trey variant, trans+gay blend, Tracy diminutive; no inherited French extradition route',
 'tradent':'explicit trado + -ent, a separate formation; no extradition route',
 'treason':'explicit Middle English through Anglo-Norman/Old French traïson, via trair or directly traditio; alternative historical ancestry does not pass through extradition'})
def validate_archive(c,old,cfg,ident,event):
 cohort={x[0] for x in ident.values()}
 for t in b.T:
  roster=cfg['archive_roster'][t]
  assert len(roster)==25 and {r[1].split('\t')[0] for r in roster}==expect and all(r[0]=='external' and r[3]>F for r in roster)
  for a in b.A:
   cell=b.cell(c,a,'rank_table=? AND model=?',(t,old));p=json.loads(cell)
   assert b.h(cell)==cfg['archive_sha256'][t][a] and p['recorded_competitors']==roster and p['model']==old and not p['global_certified']
   assert {x['lexeme'] for x in p.get('documented_candidates',[])} in (set(),cohort)
   assert {x['lexeme'] for x in p.get('unresolved_documented_source_intervals',[])}<=cohort
  r,p=map(json.loads,event['original_rank'][t])
  assert r['model']==p['model']==old and p['recorded_competitors']==roster
  assert r['open_internal_competitors']==r['open_prior_competitors']==[]
  assert r['open_external_competitors']==[[z[1],z[2]] for z in roster]
  assert {x['lexeme'] for x in r['documented_candidates']}==cohort
b.validate_archive=validate_archive
c=b.ro(sys.argv[1]);c.execute('PRAGMA query_only=ON')
route,ident,move=b.event(c,old,cfg); sup=b.supersede(c,cfg,route,ident,move);live=b.route_current(c,old,cfg,route,ident)
assert route=={s0:mid,s1:child} and live[s1]==(F,F,1)
for t in b.HOLD: assert not b.q(c,f"SELECT 1 FROM {t} WHERE instr(payload,?)>0 LIMIT 1",('"'+child+'"',))
assert not b.q(c,'SELECT 1 FROM suspended_experimental_binding WHERE model_id IN (?,?)',(mid,child))
assert not b.q(c,f'SELECT 1 FROM {b.A[0]} WHERE model IN (?,?)',(mid,child))
for m,s in ((mid,s0),(child,s1)):
 assert b.q(c,'SELECT membership_id FROM binding WHERE model_id=?',(m,))==[(s,)]
 assert b.h(b.cell(c,'membership','id=?',(s,)))==cfg['membership_pins'][s]
mem=json.loads(b.cell(c,'membership','id=?',(s1,)))
assert mem['authority']=='owner_confirmed_exact_model_review' and mem['membership_changed'] is False
assert mem['original_owner_membership']['authority']=='owner_explicit' and mem['original_owner_membership']['approved_correspondence']=='dit'
res=b.cell(c,'owner_model_resolution','scope=?',(s1,)); assert b.h(res)=='f21291b46de5fd339e21c25d166b8cd1a8c32edbf5d55060dacc2afbf65d23af'
assert all(json.loads(res)[k]==mem[k] for k in ('owner_decision','owner_decision_id','original_owner_membership','original_owner_payload_sha256','lexeme','scope','sense','membership_changed'))
dec=mem['owner_decision']
assert dec['id']==mem['owner_decision_id']
assert dec['owner_answer']=='да' and dec['production_changed'] is False and dec['scope_id']=='et11:membership:3407'
cm=b.cell(c,'model','id=?',(child,)); cp=json.loads(cm)
assert b.h(cm)==cfg['live_child_model_sha'] and cp['historical_superseded_models']==[mid] and cp['unassigned_intake_competitors']==[]
assert cp['candidates']==[dict(F=[F,F],exact_lexeme_frequency=True,lexeme=w,scopes=[s1],senses=[ident[s1][1]],word=ident[s1][2])]
models=[]
for t in b.T:
 rr=b.cell(c,t,'model=?',(child,)); pp=b.cell(c,b.POOL,'rank_table=? AND model=?',(t,child)); r,p=map(json.loads,(rr,pp))
 assert {t:b.h(rr),b.POOL:b.h(pp)}==cfg['live_rank_pins'][t][child]
 assert b.stable_open_rank(r,p) and r[b.FLAG] and r[b.STRICT] is None and p['status']=='coverage_recheck_required' and p['strict_recorded_representative'] is None
 assert all(not x['coverage_complete'] and not x['global_certified'] for x in (r,p))
 assert r['documented_representative']==p['documented_representative']==w and r['frequency_bounds']==[F,F]
 assert r['documented_candidates']==[dict(F=[F,F],lexeme=w,typed_frequency=True,word=ident[s1][2])]
 rr0=b.cell(c,t,'model=?',(mid,)); pp0=b.cell(c,b.POOL,'rank_table=? AND model=?',(t,mid)); r0,p0=map(json.loads,(rr0,pp0))
 assert {t:b.h(rr0),b.POOL:b.h(pp0)}==cfg['live_rank_pins'][t][mid]
 assert len(p0['recorded_competitors'])==5 and all(x in cfg['archive_roster'][t] and x[1].split('\t')[0] in TRAD for x in p0['recorded_competitors'])
 assert r0['open_external_competitors']==[[x[1],x[2]] for x in p0['recorded_competitors']]
 models.append(dict(rank_table=t,model=child,winner=w,F=[F,F],maximum_possible_F=0.0,documented_rival_upper={},exact_scopes={s1:ident[s1]},model_payload_sha256=b.h(cm),rank_payload_sha256=b.h(rr),current_recorded_pool_sha256=b.h(pp),predecessor=old,immediate_predecessor=mid,immediate_predecessor_rank_sha256=b.h(rr0),immediate_predecessor_pool_sha256=b.h(pp0),routed_out_scopes={s0:dict(destination=mid,identity=ident[s0],F=list(live[s0][:2]),comparison=False)},archive_pins=cfg['archive_sha256'][t],owner_history_sha256=cfg['history_sha256'],owner_move_hashes={s:b.h(x) for s,x in sorted(move.items())},owner_supersessions=sup,
  archived_contrast=[dict(edge=x,formation=notes[x[1].split('\t')[0]],source_lines=[a['line'] for a in heads[x[1].split('\t')[0]]]) for x in cfg['archive_roster'][t]]))
print(json.dumps(dict(models=models,global_certified=False,scope="six archived projections, known recorded competitor formations, exact 6.4.2 admission and owner model partition; not full inventory",frozen_heads_sha256=b.h(src)),ensure_ascii=False,sort_keys=True,indent=2))
