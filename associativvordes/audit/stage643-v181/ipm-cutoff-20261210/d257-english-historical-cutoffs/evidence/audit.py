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
ck((D['sha256'],D['rows'])==('4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99',1499161),'frozen English exact edition')
def key(s):return 'stage643:model:mir:en:'+s
model,old,adj=map(key,('latin-pivot:admiratio','prefix:direction:ad','latin-pivot:admirabilis'))
winner='et11:lexeme:7458'; owner={};docs={}
for rev,word,m in [(126,'admiration',model),(151,'admirable',adj)]:
 e,eh=payload('stage643_owner_postroot_batch_model_split_history','revision=? AND legacy_model=?',(rev,old))
 ck(e['authority']=='user_direct_correction' and e['legacy_model_survives'] and not e['comparator_arrays_copied_to_children'] and e['no_historical_membership_or_frequency_mutation'] and not any(v for v in (json.loads(e['original_model']).get('prior_frontier') or {}).values() if isinstance(v,list)))
 (sid,v),=e['exact_owner_rows'].items();sr,rh=payload('stage643_owner_postroot_batch_scope_route_history','revision=? AND scope=?',(rev,sid))
 ck(sr['exact_owner_row']==v)
 row,=C.execute('SELECT m.id,m.lexeme_id,m.sense_id,m.family,m.language,l.word,b.model_id,b.F_lower,b.F_upper,b.typed_frequency FROM binding b JOIN membership m ON m.id=b.membership_id JOIN lexical_identity l ON l.id=m.lexeme_id WHERE m.id=?',(sid,))
 ck(list(row[:3])==[v['scope'],v['lexeme'],v['sense']] and list(row[3:7])==['et11:family:mir','en',word,m])
 docs[row[1]]=dict(scope=row[0],sense=row[2],word=row[5],destination=row[6],F=list(row[7:9]),typed=bool(row[9]),revision=rev,route_sha256=rh)
 owner[rev]=(e,eh)
(sid,lex,ss,l,w0,m,lo,hi,t),=C.execute('SELECT m.id,m.lexeme_id,m.sense_id,m.language,l.word,b.model_id,b.F_lower,b.F_upper,b.typed_frequency FROM binding b JOIN membership m ON m.id=b.membership_id JOIN lexical_identity l ON l.id=m.lexeme_id WHERE b.model_id=?',(old,))
ck((sid,lex,ss,l,w0,m)==('et11:membership:7457','et11:lexeme:7457','et11:sense:7457','en','admire',old))
docs[lex]=dict(scope=sid,sense=ss,word=w0,destination=m,F=[lo,hi],typed=bool(t),decision='exact retained old admire')
def reading(ref,expect):
 (cid,raw),=C.execute("SELECT id,payload FROM stage643_v181_reconciled_census WHERE json_extract(payload,'$.language')='en' AND json_extract(payload,'$.reference')=?", (ref,))
 j=json.loads(raw); s,=j['slots']; ck(s['model']==expect and s['status']=='documented_formation_admission_separate')
 return dict(census_id=cid,census_sha256=H(raw),slot=s['source'],gloss=s['glosses'],other_editions_not_excluded=j['other_source_editions_not_excluded'])
admirate=reading('admirate\tverb',old); ableness=reading('admirableness\tnoun',adj)
historical={
'implied_admirability':{'reference':'https://www.gutenberg.org/cache/epub/29765/pg29765-images.html','support':'Webster 1913 treats noun admirability as admirableness and derives it from Latin admirabilitas; admirable ultimately admirabilis. Same first relevant -bil- event even for a separate learned borrowing.'},
'latin_admiratus':{'reference':'https://cld.bbaw.de/lemma/lat/admiror','support':'Lewis & Short documents admiratus as the Latin participle of admirari but is not evidence that the English verb is borrowed from that participle.'},
}
answers=[]
for t in ('stage643_model_rank','stage643_working_rank'):
 p,ph=payload('stage643_current_recorded_pool','rank_table=? AND model=?',(t,model)); q,qh=payload(t,'model=?',(model,))
 prev,pvh=payload('stage643_current_recorded_pool','rank_table=? AND model=?',(t,old)); alt,alh=payload('stage643_current_recorded_pool','rank_table=? AND model=?',(t,adj))
 ck(p['status']=='coverage_recheck_required' and p['documented_representative']==winner and not p['recorded_competitors'] and p['strict_recorded_representative'] is None and not q['global_certified'] and not q['coverage_complete'])
 can,=q['documented_candidates']; floor=can['F'][0]; ck(can['lexeme']==winner and can['typed_frequency'] and p['representative_F_lower']==floor and len(docs)==3)
 a,b=map(json.loads,owner[126][0]['original_rank'][t]); oldrows=b['recorded_competitors']
 ck(len(oldrows)==6 and {x['lexeme'] for x in a['documented_candidates']}==set(docs))
 ck(json.loads(owner[151][0]['original_rank'][t][1])['recorded_competitors']==oldrows)
 ck(not (set(map(tuple,prev['recorded_competitors'])) & set(map(tuple,alt['recorded_competitors']))))
 ck(set(map(tuple,prev['recorded_competitors']+alt['recorded_competitors']))==set(map(tuple,oldrows)))
 archive={}
 for tab in ('stage643_original_cap_model_disposition','stage643_archive_head_disposition','stage643_archive_POS_disposition'):
  aa,ap=payload(tab,'rank_table=? AND model=?',(t,old));ck(aa['recorded_competitors']==oldrows)
  archive[tab]=ap
  if tab=='stage643_original_cap_model_disposition': source_profiles={x['candidate']:x['nonpoint_sources'] for x in aa['external_blocker_source_intervals']}
 dispositions=[]
 for edge in oldrows:
  _,ref,orig,eff=edge
  if ref=='admirableness\tnoun':
   ck(edge in alt['recorded_competitors']); dispositions.append(dict(edge=edge,decision='exact sibling comparator retained there',destination=adj,evidence=ableness));continue
  if eff<floor:
   dispositions.append(dict(edge=edge,decision='conservatively keep immutable old cap even if not otherwise routed',retained_F_upper=eff));continue
  if ref=='admirability':
   frozen=[x for x in D['heads'] if x['word'].casefold()==ref]
   ck(edge in prev['recorded_competitors'])
   # Same first event only where every exact lexical reading agrees.
   force=[r for r in frozen if r['word']==ref and r['pos']=='noun']
   ck(len(frozen)==len(force)==1,'additional bare lexical head',ref)
   ck(force[0]['line']==391120 and 'admīrābilitās' in force[0]['etymology'] and len(force[0]['senses'])==1 and not (force[0]['senses'][0].get('form_of') or force[0]['senses'][0].get('alt_of')),'native reading incomplete')
   dispositions.append(dict(edge=edge,decision='bare spelling fully contrasted against admiration by exact whole frozen head plus historical lexical source; old row retained in its present roster',destination_scope_only=adj,old_retention=old,dictionary=force[0],source=historical['implied_admirability']));continue
  if ref in ('admirate','admirate\tverb'):
   frozen=[x for x in D['heads'] if x['word'].casefold()=='admirate'];ck(len(frozen)==1 and frozen[0]['word']=='admirate' and frozen[0]['pos']=='verb')
   ck(frozen[0]['line']==admirate['slot'][1] and admirate['slot'][3] in [frozen[0]['raw_line_sha256'],frozen[0]['body_sha256']])
   ck(len(frozen[0]['senses'])==1 and frozen[0]['senses'][0]['glosses']==admirate['gloss'])
   ck(frozen[0]['etymology']=='Back-formation from admiration. Equivalent to admire + -ate.','Latin donor not documented')
   ck(edge in prev['recorded_competitors'])
   dispositions.append(dict(edge=edge,decision='hold for current admīrātiō branch comparison; frozen English back-formation explicitly names admiration, V52/V181 prior route only contrasted the broad parent with mirabilis; preserve original active route and no admission',old_retention=old,source=historical['latin_admiratus'],census=admirate,dictionary=frozen[0],retained_F_upper=eff,prior_source_IPM=source_profiles.get(ref),historical_untyped_alias_unresolved=True));continue
  raise ValueError(ref)
 mx=max(x.get('retained_F_upper',0) for x in dispositions)
 ck(mx==66.66666666666667 and floor==31.016570790620797 and sum('prior_source_IPM' in x for x in dispositions)==2)
 answers.append(dict(rank_table=t,model=model,winner=winner,F=can['F'],maximum_possible_F=mx,proved_exact_recorded_pool=False,all_archived_edges=dispositions,archive_pins=archive,owner_pins={k:v[1] for k,v in owner.items()},scope_routes=docs,current_rank_sha256=qh,current_pool_sha256=ph,sibling_pool_sha256=alh,retained_parent_pool_sha256=pvh,exact_dictionary_receipt_sha256=hashlib.sha256(dp).hexdigest(),recorded_only=True,coverage_complete=False,global_certified=False))
print(json.dumps(answers,ensure_ascii=False,indent=2,sort_keys=True))
