"""Read-only recorded child contrasts. The old comparator paths remain untouched."""
import json,sys
from pathlib import Path
import base_compile as b
here=Path(__file__).resolve().parent
assert b.h((here/'base_compile.py').read_text())=='7c8c7a444f95bda49f78fd7060f0b2aa3e5d20cf418d92184270d4bd932f7c3a'
lock=(here/'locks.json').read_text(); raw=Path(sys.argv[2]).read_text()
assert b.h(lock)=='be1ffe41e54822bc8c4d7ed47ab3cc8a3725a89e3e3a08af258eb7132bece871'
assert b.h(raw)=='e10be8c17460149ba1922e9796ee7c969363181e63c2a305ce40f8c87bd2661f'
plans=json.loads(lock); source=json.loads(raw); heads=source['heads']
assert source['line_count']==1499161
DATA={
 'subordinately\tadv':('From subordinate + -ly.',1,'subordinate adjective, not the noun subordination','https://upload.wikimedia.org/wikipedia/commons/c/cd/The_Century_dictionary_-_an_encyclopedic_lexicon_of_the_English_language-_prepared_under_the_superintendence_of_William_Dwight_Whitney_%28IA_centurydictipt2100whituoft%29.pdf#page=38'),
 'subordinator\tnoun':('From subordinate + -or.',2,'both grammar marker and person nouns use the subordinate base in the pinned entire article; no assumed membership','https://discovery.ucl.ac.uk/id/eprint/13312/1/13312.pdf#page=12'),
 'enumerative\tadj':('From enumerate + -ive.',1,'enumerate verb formation; semantic definition names enumeration, not a derivational donor','https://www.oxfordlearnersdictionaries.com/definition/english/enumerate'),
 'enumerator\tnoun':('From enumerate + -or.',2,'explicit verb formation, also strictly below the child floor','https://www.oxfordlearnersdictionaries.com/definition/english/enumerate'),
 'renumerate\tverb':('From re- + enumerate.',2,'frozen re + enumerate versus Webster Latin renumeratus < renumerare < re + numerare; neither theory derives either reading from enumeratio','https://www.bibliomania.com/2/3/257/1209/23856/3.html'),
 'invertase\tnoun':('From invert + -ase.',1,'invert verb and historical invert-sugar process; naming the chemical process inversion does not establish a nominal donor','https://pubs.acs.org/doi/10.1021/ja01936a006'),
 'invertor\tnoun':('From invert + -or.',3,'exact generic and electrical etymology confirmed independently by Century; distinct modern electrical sense in Collins; exact anatomical this verb branch already documented separately','https://upload.wikimedia.org/wikipedia/commons/1/14/The_Century_dictionary_-_an_encyclopedic_lexicon_of_the_English_language-_prepared_under_the_superintendence_of_William_Dwight_Whitney_%28IA_centurydictipt1100whituoft%29.pdf#page=194')
}
def validate_archive(c,old,cfg,ident,event):
 cohort={x[0] for x in ident.values()}
 for t in b.T:
  roster=cfg['retained_roster'][t]
  for a in b.A:
   cell=b.cell(c,a,'rank_table=? AND model=?',(t,old));p=json.loads(cell)
   assert b.h(cell)==cfg['archive_sha256'][t][a] and p['recorded_competitors']==roster and p['model']==old and not p['global_certified']
   assert {x['lexeme'] for x in p.get('documented_candidates',[])} in (set(),cohort)
   assert {x['lexeme'] for x in p.get('unresolved_documented_source_intervals',[])}<=cohort
  r,p=map(json.loads,event['original_rank'][t])
  assert r['model']==p['model']==old and p['recorded_competitors']==roster
  assert r['open_internal_competitors']==r['open_prior_competitors']==[]
  assert all(q in [[z[1],z[2]] for z in roster] for q in r['open_external_competitors'])
  assert {x['lexeme'] for x in r['documented_candidates']}==cohort
b.validate_archive=validate_archive
with b.ro(sys.argv[1]) as c:
 c.execute('PRAGMA query_only=ON'); models=[]
 for cfg in plans:
  old,child,w=(cfg[k] for k in ('predecessor','child','winner'))
  rt,ids,move=b.event(c,old,cfg); assert not b.supersede(c,cfg,rt,ids,move)
  assert len(rt)==2 and set(rt.values())=={old,child}
  records={}
  for s,m in rt.items():
   rec,=b.q(c,'select b.model_id,m.lexeme_id,m.sense_id,i.word,b.F_lower,b.F_upper,b.typed_frequency from binding b join membership m on m.id=b.membership_id join lexical_identity i on i.id=m.lexeme_id where b.membership_id=?',(s,))
   assert rec[:4]==(m,*ids[s]) and b.h(b.cell(c,'membership','id=?',(s,)))==cfg['membership_pins'][s]
   assert b.q(c,'select membership_id from binding where model_id=?',(m,))==[(s,)]
   assert not b.q(c,'select 1 from suspended_experimental_binding where model_id=? OR scope=?',(m,s))
   records[m]=(s,rec)
  for t in b.HOLD: assert not b.q(c,f"SELECT 1 FROM {t} WHERE instr(payload,?)>0 LIMIT 1",('"'+child+'"',))
  assert not b.q(c,f'SELECT 1 FROM {b.A[0]} WHERE model=?',(child,))
  s,rec=records[child]; assert ids[s][0]==w
  cpraw=b.cell(c,'model','id=?',(child,)); cp=json.loads(cpraw)
  assert b.h(cpraw)==cfg['model_pins'][child] and b.h(b.cell(c,'model','id=?',(old,)))==cfg['model_pins'][old]
  assert cp['unassigned_intake_competitors']==[] and cp.get('conditional_representative') is None
  assert cp['candidates']==[dict(F=list(rec[4:6]),exact_lexeme_frequency=bool(rec[6]),lexeme=w,scopes=[s],senses=[ids[s][1]],word=ids[s][2])]
  comparators={}
  for ref,pin in cfg['census_pins'].items():
   name,pos=ref.split('\t'); formation,n,note,ind=DATA[ref]
   z=b.cell(c,'stage643_v181_reconciled_census',"json_extract(payload,'$.language')='en' AND json_extract(payload,'$.reference')=?",(ref,))
   zz=json.loads(z)
   assert b.h(z)==pin and len(zz['slots'])==n
   head,=[a for a in heads[name] if a['pos']==pos]
   assert head['etymology_text'].splitlines()[-1]==formation and len(head['senses'])==n
   assert all(v.get('model')!=child and v['source'][1]==head['line'] and v['source'][2]==a['slot'] and v['source'][-1]==a.get('id')
              and v['glosses']==a['glosses'] for v,a in zip(zz['slots'],head['senses'],strict=True))
   comparators[ref]=dict(source_line=head['line'],source_sha256=head['sha256'],slots=head['senses'],formation=formation,contrast=note,
    independent_witness=ind,prior_census_sha256=pin,prior_statuses=[v['status'] for v in zz['slots']],no_membership_admission=True)
  for t in b.T:
   rb=b.cell(c,t,'model=?',(child,)); pb=b.cell(c,b.POOL,'rank_table=? AND model=?',(t,child)); r,p=map(json.loads,(rb,pb))
   r0b=b.cell(c,t,'model=?',(old,));p0b=b.cell(c,b.POOL,'rank_table=? AND model=?',(t,old));r0,p0=map(json.loads,(r0b,p0b))
   assert cfg['rank_pins'][t]=={old:[b.h(r0b),b.h(p0b)],child:[b.h(rb),b.h(pb)]}
   assert b.stable_open_rank(r,p) and r[b.FLAG] and r[b.STRICT] is None and p['strict_recorded_representative'] is None
   assert r['documented_representative']==p['documented_representative']==w and r['frequency_bounds']==list(rec[4:6]) and p['representative_F_lower']==rec[4]>0
   assert all(not x['coverage_complete'] and not x['global_certified'] for x in (r,p))
   assert r['documented_candidates']==[dict(F=list(rec[4:6]),lexeme=w,typed_frequency=bool(rec[6]),word=ids[s][2])]
   assert p0['recorded_competitors']==cfg['retained_roster'][t] and set(comparators)=={x[1] for x in p0['recorded_competitors']}
   assert not r0['open_internal_competitors'] and not r0['open_prior_competitors']
   models.append(dict(rank_table=t,model=child,winner=w,F=list(rec[4:6]),maximum_possible_F=0.0,documented_rival_upper={},exact_scopes={s:ids[s]},
    model_payload_sha256=b.h(cpraw),rank_payload_sha256=b.h(rb),current_recorded_pool_sha256=b.h(pb),predecessor=old,
    retained_predecessor_rank_sha256=b.h(r0b),retained_predecessor_pool_sha256=b.h(p0b),archive_pins=cfg['archive_sha256'][t],
    owner_history_sha256=cfg['history_sha256'],owner_move_hashes={s:b.h(q) for s,q in sorted(move.items())},
    retained_contrast=[dict(edge=x,**comparators[x[1]]) for x in p0['recorded_competitors']]))
ordin=[m for m in models if ':ordin:' in m['model']]
assert len(ordin)==2
blockers=[dict(model=ordin[0]['model'],acknowledged_scope_holds=True,blocker="Independent Century supports subordinately but no independently specific historical first formation found for both held subordinator readings (grammar marker and person); same frozen article or independent sense use alone is not used to release the child.",source_only_proposed_contrasts=ordin)]
models=[m for m in models if ':ordin:' not in m['model']]
assert len(models)==4
print(json.dumps(dict(models=models,blockers=blockers,global_certified=False,scope="exact owner scope and typed historical contrasts in recorded ranking only; preserve all predecessor edges and original holds",frozen_heads_sha256=b.h(raw)),ensure_ascii=False,sort_keys=True,indent=2))
