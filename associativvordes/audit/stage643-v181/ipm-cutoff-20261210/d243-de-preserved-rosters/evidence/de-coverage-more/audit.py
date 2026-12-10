import sqlite3,json,hashlib,sys,math
from pathlib import Path
C=sqlite3.connect(Path(sys.argv[1]).resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def H(s):return hashlib.sha256(s.encode()).hexdigest()
def ck(v,*d):
 if not v:raise ValueError(d or 'guard')
def payload(t,w,a):
 (p,),=C.execute(f'SELECT payload FROM {t} WHERE {w}',a)
 return json.loads(p),H(p)
def key(s):return 'stage643:model:'+s
cases=[('fac:de:latin-pivot:effectivus','fac:de:prefix:out:ex',(127,), 'fac:de:prefix:out:ex','et11:lexeme:1220',9),('tend:de:latin-pivot:intentio','tend:de:prefix:direction:in',(128,133,144),'tend:de:latin-pivot:intensivus','et11:lexeme:11866',10)]
R=[]
for model0,old0,revs,sib0,winner,expected in cases:
 model,old,sib=map(key,(model0,old0,sib0)); fac=model0.startswith('fac:')
 E={rev:payload('stage643_owner_postroot_batch_model_split_history','revision=? AND legacy_model=?',(rev,old)) for rev in revs}
 dst={}
 for rev,(ob,pin) in E.items():
  ck(ob['authority']=='user_direct_correction' and not ob['comparator_arrays_copied_to_children'] and ob['no_historical_membership_or_frequency_mutation'] and ob['archived_original_competitors_require_scope_routing']==(rev==144),'owner event')
  ck(not any(v for v in (json.loads(ob['original_model']).get('prior_frontier') or {}).values() if isinstance(v,list)),'unexpected archived anonymous frontier')
  for sid,v in ob['exact_owner_rows'].items():
   sr,hashroute=payload('stage643_owner_postroot_batch_scope_route_history','revision=? AND scope=?',(rev,sid))
   ck(sr['exact_owner_row']==v)
   row,=C.execute('SELECT m.id,m.lexeme_id,m.sense_id,m.family,m.language,l.word,b.model_id,b.F_lower,b.F_upper,b.typed_frequency FROM binding b JOIN membership m ON m.id=b.membership_id JOIN lexical_identity l ON l.id=m.lexeme_id WHERE m.id=?',(sid,))
   ck(list(row[:3])==[v['scope'],v['lexeme'],v['sense']] and row[3]=='et11:family:'+model0.split(':')[0] and list(row[4:7])==['de',v['word'],v['new_model']])
   dst[row[1]]=dict(scope=row[0],sense=row[2],word=row[5],destination=row[6],F=list(row[7:9]),typed=bool(row[9]),revision=rev,route_sha256=hashroute)
 if fac:
  v=E[127][0]
  ck(v['legacy_model_survives'])
  (sid,lex,sense,f,l,w,m,lo,hi,t),=C.execute('SELECT m.id,m.lexeme_id,m.sense_id,m.family,m.language,l.word,b.model_id,b.F_lower,b.F_upper,b.typed_frequency FROM binding b JOIN membership m ON m.id=b.membership_id JOIN lexical_identity l ON l.id=m.lexeme_id WHERE b.model_id=?',(old,))
  ck((sid,lex,sense,f,l,w,m,t)==('et11:membership:1219','et11:lexeme:1219','et11:sense:1219','et11:family:fac','de','Effekt',old,1))
  dst[lex]=dict(scope=sid,sense=sense,word=w,destination=m,F=[lo,hi],typed=True,classification='exact retained old Effekt')
 else:ck(not E[144][0]['legacy_model_survives'] and not C.execute('SELECT id FROM model WHERE id=?',(old,)).fetchall())
 for t in ('stage643_model_rank','stage643_working_rank'):
  a,ah=payload(t,'model=?',(model,)); p,ph=payload('stage643_current_recorded_pool','rank_table=? AND model=?',(t,model))
  s,sp=payload('stage643_current_recorded_pool','rank_table=? AND model=?',(t,sib))
  ck(a['new_or_changed_model_competitor_coverage_requires_recheck'] and not a['coverage_complete'] and not a['global_certified'] and p['status']=='coverage_recheck_required' and not p['unbounded_or_overlapping_recorded_competitors'])
  ck(p['strict_recorded_representative'] is None and p['documented_representative']==winner)
  w,=[x for x in a['documented_candidates'] if x['lexeme']==winner]; F=w['F'][0];ck(w['typed_frequency'] and p['representative_F_lower']==F and F>0)
  first,oldpool=map(json.loads,E[revs[0]][0]['original_rank'][t]); oldedges=oldpool['recorded_competitors']
  ck(len(oldedges)==expected and all(x[0]=='external' and x[1] is not None for x in oldedges))
  ck(set(dst)=={x['lexeme'] for x in first['documented_candidates']},'unreconciled documented row')
  mine={i for i,r in dst.items() if r['destination']==model}
  ck(mine=={x['lexeme'] for x in a['documented_candidates']})
  ck({r['scope'] for i,r in dst.items() if i in mine}==set(x for x, in C.execute('SELECT membership_id FROM binding WHERE model_id=?',(model,))))
  hashes={}
  for table in ('stage643_original_cap_model_disposition','stage643_archive_head_disposition','stage643_archive_POS_disposition'):
   o,h=payload(table,'rank_table=? AND model=?',(t,old));ck(o['recorded_competitors']==oldedges)
   hashes[table]=h
   if table=='stage643_original_cap_model_disposition': source_profiles={x['candidate']:x['nonpoint_sources'] for x in o.get('external_blocker_source_intervals',[])}
  for rev in revs:
   ck(json.loads(E[rev][0]['original_rank'][t][1])['recorded_competitors']==oldedges)
  corr=[]
  for edge in oldedges:
   _,ref,full,eff=edge
   if edge in p['recorded_competitors']:
    corr.append(dict(edge=edge,decision='retained in current exact pool',maximum_F=eff));continue
   if edge in s['recorded_competitors']:
    d=C.execute("SELECT id,payload FROM stage643_v181_reconciled_census WHERE json_extract(payload,'$.language')='de' AND json_extract(payload,'$.reference')=?", (ref,)).fetchall()
    if len(d)==1 and json.loads(d[0][1])['v181_whole_typed_model']==sib:
     corr.append(dict(edge=edge,decision='exact V181 typed comparator retained on proved distinct branch',destination=sib,census_key=d[0][0],census_sha256=H(d[0][1]),maximum_F=0.0));continue
   if eff<F:
    corr.append(dict(edge=edge,decision='retain proof-only old rival at its original conservative cap, whether routing resolved or not',maximum_F=eff));continue
   why={'energieintensiv':'exact typed sibling exists but original bare archive reference has no admitted exact typed alias lock; normative remains unknown so web alone cannot close',
        'intensivieren':'exact typed sibling exists but original bare archive reference has no admitted exact typed alias lock; original finite upper already 27.6631604; do not copy typed disposition to bare',
        'intensivstation':'exact admitted noun scope V144 belongs to intensive branch; separate bare archived comparator without exact alias lock remains; old typed/spelling web upper 3.189366 and F 28.1109333'}
   corr.append(dict(edge=edge,decision='held until archival alias route or stricter source proof',reason=why[ref],maximum_F=eff,prior_source_IPM=source_profiles.get(ref)))
  ck([x['edge'] for x in corr]==oldedges)
  maxF=max([x['maximum_F'] for x in corr]+[x['F'][1] for x in a['documented_candidates'] if x['lexeme']!=winner])
  R.append(dict(rank_table=t,model=model,winner=winner,F=w['F'],maximum_possible_F=maxF,proved_exact_recorded_pool=maxF<F,recorded_only=True,coverage_complete=False,global_certified=False,owner_hashes={rev:E[rev][1] for rev in revs},current_rank_sha256=ah,current_pool_sha256=ph,sibling_current_pool_sha256=sp,old_archive_sha256=hashes,archived_edges=corr,live_edges=p['recorded_competitors'],scope_routes=dst))
print(json.dumps(R,ensure_ascii=False,indent=2,sort_keys=True))
