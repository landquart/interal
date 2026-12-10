import sqlite3,json,hashlib,sys
from pathlib import Path
C=sqlite3.connect(Path(sys.argv[1]).resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
p='stage643:model:ag:de:prefix:between:inter'; m=p+':postroot:action:tion'; sib=p+':postroot:quality:iv'; other='stage643:model:inter:de:compound:inter-actio'
def need(x):
 if not x:raise ValueError('roster lock failed')
def read(t,w,a):
 (s,),=C.execute(f'SELECT payload FROM {t} WHERE {w}',a)
 return json.loads(s),hashlib.sha256(s.encode()).hexdigest()
edge=['external','Interaktionismus\tnoun',66.66666666666667,2.6883722719287735]
prev,pin=read('stage643_owner_postroot_batch_model_split','legacy_model=?',(p,))
scope={f'et11:membership:{k}':(f'et11:lexeme:{k}',f'et11:sense:{k}',w,md) for k,w,md in [(1578,'interaktiv',sib),(1579,'Interaktion',m),(1580,'Interaktivität',sib)]}
need(set(prev['exact_owner_rows'])==set(scope) and prev['archived_original_competitors_require_scope_routing'] and not prev['comparator_arrays_copied_to_children'])
for k,l,s,w,dst in C.execute('SELECT m.id,m.lexeme_id,m.sense_id,l.word,b.model_id FROM membership m JOIN lexical_identity l ON l.id=m.lexeme_id JOIN binding b ON b.membership_id=m.id WHERE b.model_id IN (?,?) ORDER BY m.id',(m,sib)):
 need(scope.pop(k)==(l,s,w,dst) and prev['exact_owner_rows'][k]['new_model']==dst)
need(not scope)
active,cpin=read('stage643_v181_reconciled_census','id=?',('6d762522779701f2c9487fcd1b0c445f3bd103a3e8f0959ccb2ed71449c5eea0',))
separate,ipin=read('stage643_v181_reconciled_census','id=?',('21872d1885985c45088bfb1f1aacac9710f1e5f668385ce5182c5f50193d34de',))
need(active['family']=='et11:family:ag' and active['reference']==edge[1] and active['v159_whole_typed_model']==active['v181_whole_typed_model']==m and active['whole_typed_model'] is None and active['other_source_editions_not_excluded'])
need(separate['family']=='et11:family:inter' and separate['v181_whole_typed_model'] is None and separate['all_prior_source_roles'][0]['model']==other)
rows=[]
for t in ('stage643_model_rank','stage643_working_rank'):
 proof,d194=read('stage643_exact_owner_route_worst_case_d194','rank_table=? AND model=?',(t,sib))
 for tab,sha in proof['archive_pins'].items():
  a,h=read(tab,'rank_table=? AND model=?',(t,p));need(h==sha and a['recorded_competitors']==[edge] and {x['lexeme'] for x in a['documented_candidates']}=={f'et11:lexeme:{k}' for k in (1578,1579,1580)} if 'documented_candidates' in a else h==sha and a['recorded_competitors']==[edge])
 need(proof['owner_event_pins']['base']==pin and proof['routed_out_scopes']['et11:membership:1579']['destination']==m)
 q,qpin=read('stage643_current_recorded_pool','rank_table=? AND model=?',(t,m));r,rpin=read(t,'model=?',(m,))
 cand,=r['documented_candidates'];lo,hi=cand['F']
 need(q['recorded_competitors']==[edge] and r['open_external_competitors']==[edge[1:3]] and not r['open_internal_competitors'] and not r['open_prior_competitors'])
 need(q['representative_F_lower']==lo>edge[-1] and cand['lexeme']=='et11:lexeme:1579' and not q['coverage_complete'] and not q['global_certified'] and q['status']=='coverage_recheck_required' and q['strict_recorded_representative'] is None)
 rows.append(dict(rank_table=t,model=m,winner=cand['lexeme'],F=[lo,hi],maximum_possible_F=edge[-1],live_q=qpin,live_rank=rpin,d194_sibling=d194,archive_pins=proof['archive_pins'],owner_split_pin=pin,census_pin=cpin,distinct_INTER_pin=ipin,rival=edge,global_certified=False,typed_gate_currently_passes=cand['typed_frequency']))
print(json.dumps(rows,sort_keys=True,ensure_ascii=False,indent=2))
