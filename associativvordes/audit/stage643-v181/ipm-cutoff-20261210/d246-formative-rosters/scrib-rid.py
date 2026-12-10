import sqlite3,json,hashlib,sys
from pathlib import Path
C=sqlite3.connect(Path(sys.argv[1]).resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
dp=Path(sys.argv[2]).read_bytes(); D=json.loads(dp)
def H(s):return hashlib.sha256(s.encode()).hexdigest()
def ck(v,*d):
 if not v:raise ValueError(d or 'guard')
def payload(t,w,a):
 (p,),=C.execute(f'SELECT payload FROM {t} WHERE {w}',a)
 return json.loads(p),H(p)
def key(s):return 'stage643:model:'+s
cases=[
 ('scrib:en:latin-pivot:inscriptio','scrib:en:prefix:direction:in',(130,),('et11:lexeme:469','inscription'),('et11:lexeme:486','inscribe'),3,'inscribable'),
 ('rid:en:latin-pivot:derisio','rid:en:prefix:down:de',(145,159),('et11:lexeme:10027','derision'),('et11:lexeme:10026','deride'),2,'derisiveness'),
 ('memor:en:french-pivot:remembrance','memor:en:prefix:back:re',(155,),('et11:lexeme:6946','remembrance'),None,1,'remembrancer')]
def normrow(r):return dict(word=r['word'],pos=r['pos'],line=r['line'],source_row_sha256=r['sha256'],etymology=r['etymology_text'],source_slots=[dict(glosses=s.get('glosses'),id=s.get('id'),alt_of=s.get('alt_of'),form_of=s.get('form_of')) for s in r['senses']])
def head(w,p):
 r,=[r for r in D if r['word']==w and r['pos']==p]
 return normrow(r)
def tracked(ref):
 (cid,raw),=C.execute("SELECT id,payload FROM stage643_v181_reconciled_census WHERE json_extract(payload,'$.language')='en' AND json_extract(payload,'$.reference')=?", (ref,))
 j=json.loads(raw); slots=[{k:s.get(k) for k in ('source','status','glosses','model','holds','v156_exact_prior_holds')} for s in j['slots']]
 try:
  wh,po=ref.split('\t'); ht=head(wh,po)
 except ValueError:ht=None
 if ht:
  ck(j['source_articles']==1 and not j['supplementary_slots'] and len(slots)==len(ht['source_slots']),'whole source coverage drift')
  for s,a in zip(slots,ht['source_slots'],strict=True):
   ck(s['source'][:2]==['4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99',ht['line']] and s['source'][3:]==[ht['source_row_sha256'],a['id']] and s['glosses']==a['glosses'],'morphology source locator drift')
 return dict(census_id=cid,census_sha256=H(raw),census_whole_model=j['v181_whole_typed_model'],slots=slots,head=ht,other_editions_not_excluded=j['other_source_editions_not_excluded'])
def admitted(b,model):
 return C.execute('SELECT m.id,m.lexeme_id,m.sense_id,m.family,m.language,l.word,b.model_id,b.F_lower,b.F_upper,b.typed_frequency FROM binding b JOIN membership m ON m.id=b.membership_id JOIN lexical_identity l ON l.id=m.lexeme_id WHERE '+b,(model,)).fetchall()
answers=[]
for mod,parent,revs,(winner,ww),oldwinner,n,variant in cases:
 model,old=key(mod),key(parent); E={rev:payload('stage643_owner_postroot_batch_model_split_history','revision=? AND legacy_model=?',(rev,old)) for rev in revs}; all_doc={}
 for rev,(e,eh) in E.items():
  ck(e['authority']=='user_direct_correction' and not e['comparator_arrays_copied_to_children'] and e['no_historical_membership_or_frequency_mutation'] and not any(v for v in (json.loads(e['original_model']).get('prior_frontier') or {}).values() if isinstance(v,list)))
  for sid,v in e['exact_owner_rows'].items():
   sr,rh=payload('stage643_owner_postroot_batch_scope_route_history','revision=? AND scope=?',(rev,sid));ck(sr['exact_owner_row']==v)
   row,=admitted('m.id=?',sid); ck(list(row[:3])==[v['scope'],v['lexeme'],v['sense']] and row[3]=='et11:family:'+mod.split(':')[0] and list(row[4:7])==['en',v['word'],v['new_model']])
   all_doc[row[1]]=dict(scope=row[0],sense=row[2],word=row[5],destination=row[6],F=list(row[7:9]),typed=bool(row[9]),revision=rev,route_sha256=rh)
 if oldwinner:
  (sid,lex,sense,f,l,w0,m,lo,hi,t),=admitted('b.model_id=?',old)
  ck((lex,w0)==oldwinner and l=='en' and m==old)
  all_doc[lex]=dict(scope=sid,sense=sense,word=w0,destination=m,F=[lo,hi],typed=bool(t),decision='retained separate predecessor')
 else:ck(not admitted('b.model_id=?',old))
 target_source=head(ww,'noun')
 for t in ('stage643_model_rank','stage643_working_rank'):
  a,ah=payload(t,'model=?',(model,)); p,ph=payload('stage643_current_recorded_pool','rank_table=? AND model=?',(t,model))
  ck(a['new_or_changed_model_competitor_coverage_requires_recheck'] and not a['coverage_complete'] and not a['global_certified'] and p['status']=='coverage_recheck_required' and not p['unbounded_or_overlapping_recorded_competitors'] and not p['recorded_competitors'])
  ck(p['strict_recorded_representative'] is None and p['documented_representative']==winner)
  z,=a['documented_candidates']; floor=z['F'][0];ck(z['lexeme']==winner and z['typed_frequency'] and p['representative_F_lower']==floor and floor>0)
  first,oldpool=map(json.loads,E[revs[0]][0]['original_rank'][t]); oldedges=oldpool['recorded_competitors']
  ck(len(oldedges)==n and all(x[0]=='external' and x[1] is not None for x in oldedges));ck(set(all_doc)=={x['lexeme'] for x in first['documented_candidates']})
  ck([i for i,r in all_doc.items() if r['destination']==model]==[winner])
  ck({r['scope'] for i,r in all_doc.items() if i==winner}=={x[0] for x in admitted('b.model_id=?',model)})
  hashes={}
  for table in ('stage643_original_cap_model_disposition','stage643_archive_head_disposition','stage643_archive_POS_disposition','stage643_extended_POS_disposition','stage643_shared_head_disposition','stage643_locator_POS_disposition'):
   o,h=payload(table,'rank_table=? AND model=?',(t,old));ck(o['recorded_competitors']==oldedges)
   hashes[table]=h
   if table=='stage643_original_cap_model_disposition': source_profiles={x['candidate']:x['nonpoint_sources'] for x in o.get('external_blocker_source_intervals',[])}
  for rev in revs:ck(json.loads(E[rev][0]['original_rank'][t][1])['recorded_competitors']==oldedges)
  corr=[]; pold=None
  if oldwinner:
   op,oh=payload('stage643_current_recorded_pool','rank_table=? AND model=?',(t,old));ck(op['recorded_competitors']==oldedges);pold=oh
  for edge in oldedges:
   _,ref,orig,eff=edge; d=tracked(ref)
   if not ref.startswith(variant+'\t'):
    ck(d['census_whole_model']==old)
    corr.append(dict(edge=edge,decision='exact current different route, no source-cap transfer or membership change',route=old,source=d));continue
   ht=d['head'];ck(ht and d['other_editions_not_excluded'])
   if variant=='inscribable':
    ck(ht['line']==316482 and 'From inscribe + -able.' in ht['etymology'] and 'Latin īnscrīptiō' in target_source['etymology'])
    ck(len(d['slots'])==1 and d['slots'][0]['status']=='prior_exact_scope_hold')
    row,=[r for r in d['slots'][0]['v156_exact_prior_holds'] if r['table']=='stage643_v59_exact_moderation_and_model_cohorts']
    ev,eh=payload(row['table'],'model=? AND reference=? AND reading=?',(old,ref,row['key']))
    ck(eh==row['sha256'] and not ev['membership_admitted'] and ev['underlying_source']['role']=='scoped_alternate_branch_held_no_archive_reading_transfer' and ev['underlying_source']['v56_typed_rank_attachment']['exact_typed_rank_row']==edge)
    corr.append(dict(edge=edge,decision='orthogonal first formation for exact geometry adjective only: inscribe + -able vs inscriptio; V59 protected prior semantic/admission hold remains, edge stays active in parent',retained_old_route=old,source=d,prior_scope_hash=eh));continue
   if variant=='derisiveness':
    sib=key('rid:en:native-suffix:adjectival:-ive')
    ad=head('derisive','adj')
    ck(ad['line']==108207 and 'participle stem' in ad['etymology'] and '+ -ive' in ad['etymology'])
    ck(ht['line']==195886 and 'From derisive + -ness.' in ht['etymology'] and 'dērīsiō' in target_source['etymology'])
    ck(len(d['slots'])==2 and all(r['model']==sib and r['status']=='documented_formation_admission_separate' and not r['holds'] for r in d['slots']))
    anchor,=admitted('b.model_id=?',sib); ck(anchor[0:3]==('et11:membership:10029','et11:lexeme:10029','et11:sense:10029') and anchor[5]=='derisive' and all_doc[anchor[1]]['revision']==159)
    corr.append(dict(edge=edge,decision='both exact frozen noun slots inherit derisive as first adjectival route; bound only the target comparison, keep edge and provisional state where they stand',contrast_route=sib,retained_old_route=old,source=d,recipient_adjective=ad));continue
   ck(variant=='remembrancer' and 'From remembrance + -er.' in ht['etymology'] and ht['line']==202008)
   ck(len(d['slots'])==5 and all(r['model']==model and r['status']=='documented_formation_admission_separate' for r in d['slots'][:4]) and d['slots'][4]['status']=='nonindependent_or_gloss_missing')
   corr.append(dict(edge=edge,decision='same branch positive unresolved recorded rival; preserve all slots and alias, no promotion',source=d,retained_F_upper=eff,prior_source_IPM=source_profiles.get(ref)))
  ck([x['edge'] for x in corr]==oldedges)
  mx=max([x.get('retained_F_upper',0) for x in corr])
  answers.append(dict(rank_table=t,model=model,winner=winner,F=z['F'],maximum_possible_F=mx,proved_exact_recorded_pool=mx<floor,recorded_only=True,coverage_complete=False,global_certified=False,owner_hashes={rev:E[rev][1] for rev in revs},current_rank_sha256=ah,current_pool_sha256=ph,surviving_parent_pool_sha256=pold,old_archive_sha256=hashes,archived_edges=corr,live_edges=p['recorded_competitors'],scope_routes=all_doc,incumbent_original_dictionary=target_source,deduplicated_source_scan_sha256=hashlib.sha256(dp).hexdigest()))
print(json.dumps(answers,ensure_ascii=False,indent=2,sort_keys=True))
