"""One exact lexical floor. plan() is read-only; apply() uses a savepoint. No publication."""
from pathlib import Path
import hashlib,json,math,os,sys
D=Path(__file__).parent
LEGACY=Path(os.environ['INTERAL_PINNED_POS_REPLAY_DIR'])
AF=Path(os.environ['INTERAL_AUTOMATIC_FREQUENCY_DIR'])
P=D/'de-interaktion-exact-finite-rank-proof.json'
P_SHA='c42471b8f7e392c8fff83608040720f88f56026f2ab33728d748d303c79713b8'
M='stage643:model:inter:de:compound:inter-actio'
L='et11:lexeme:373'; S='et11:membership:373'; SS='et11:sense:373'
AGL='et11:lexeme:1579'; AGS='et11:membership:1579'; AGM='stage643:model:ag:de:prefix:between:inter'
SID='de/hermit_2018_de_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json'
W='Interaktion';EXT='Interaktionismus';UP=2.6883722719287735
EXT_ROWS=[['external',EXT+'\tnoun',100,UP]]
BEFORE=[0,0.984878]
TABLES=('stage643_model_rank','stage643_working_rank')
K='strict_representative_within_documented_and_recorded_residual_pool'
EID='stage643-de-interaktion-exact-single-hermit:'+L
STATE='bounded_reconciled_POS_aggregate'
def require(ok,msg):
 if not ok: raise ValueError(msg)
def fingerprint(data):return hashlib.sha256(data.encode() if isinstance(data,str) else data).hexdigest()
for base,name,want in [(AF,'automatic_frequency','f9c6fef4d829a31c4f2eaae012210fe4844d8ca78d8f8e3a8b744926f2aaee22'),(LEGACY,'recorded_pool','598eccf7cb26c3b3e49f79b41dcbed0bbdc8fe196167c9e094f5c5889d3c7e58'),(LEGACY,'resolve_head_ipm','d6b789db590cba83705c8c9d27a7253d8f2da4a9b49039051bd952e865ce7595')]:
 require(fingerprint((base/(name+'.py')).read_bytes())==want,'approved replay code drift: '+name)
sys.path[:0]=[str(AF),str(LEGACY)]
from automatic_frequency import canon,recalc,intersect
from resolve_head_ipm import rank_update
from recorded_pool import classify
def one(db,sql,args=()):
 rs=db.execute(sql,args).fetchall(); require(len(rs)==1,'missing or ambiguous exact SQL witness: '+sql);return rs[0]
def close(a,b):
 return len(a)==len(b) and all(math.isclose(x,y,abs_tol=1e-12,rel_tol=0) for x,y in zip(a,b))
def proof():
 raw=P.read_bytes();require(fingerprint(raw)==P_SHA,'frequency proof lock')
 x=json.loads(raw);require((x['scope'],x['lexeme'],x['sense'],x['model'],x['source'],x['word'])==(S,L,SS,M,SID,W),'frequency proof identity drift')
 den=x['prepared_denominator']; rows=[t for t in x['all_actual_mapped_interaktion_rows'] if t['normalized_lemma']=='interaktion']
 require(den==155349177 and {(t['line'],t['word'],t['count']) for t in rows}=={(27996,'interaktion',153)} and x['raw_exact_singular_count']==153,'wrong approved original forms')
 amount=math.floor(153*10**12/den)/10**6-0.000001
 require(abs(amount-x['proved_lower_ipm'])<1e-14 and x['approved_exact_row'][2]=='0.984878' and x['sole_outside']['F_upper']==UP,'approved source display/floor drift')
 e=dict(evidence_id=EID,scope='verified_exact_literal_noun_lexeme_lower_not_sense',lexeme=L,membership=S,sense=SS,model=M,language='de',word=W,source=SID,source_sha256=x['source_pins']['approved_sha256'],raw_sha256=x['source_pins']['raw_sha256'],proof_sha256=P_SHA,denominator=den,raw_rows=rows,IPM=[x['proved_lower_ipm'],BEFORE[1]],sense_IPM_certified=False,lexical_point=False,other_archive_model_scope_unchanged=AGS)
 return x,e
def plan(db,lane):
 x,e=proof(); g=x['rank_guards'][lane]
 ag_scope,ag_lex,ag_sense=one(db,'select payload,lexeme_id,sense_id from membership where id=?',(AGS,))
 ag_l,=one(db,'select payload from ipm_lexeme where id=? and word=? and language=?',(AGL,W,'de'))
 require(fingerprint(ag_l)==g['distinct_known_exact_duplicate_lexeme_sha256']
         and (ag_lex,ag_sense)==(AGL,'et11:sense:1579'),'other identical-head archive lexeme/sense drift')
 new_model=AGM+':postroot:action:tion'
 require(one(db,'select model_id,F_lower,F_upper,typed_frequency from binding where membership_id=?',(AGS,))==(new_model,0.0,30.757981176986345,0),'other archive split or frequency changed')
 old_id,new_id,raw=one(db,'select legacy_model,child_model,payload from stage643_owner_postroot_batch_scope_route where scope=?',(AGS,))
 expected={
  'less':('d8d238b6bce31706084f754bd8895fbcfc472799b5f44e1592f2d85c7c1a2cfd','a6c4dcc6da5e2a2258bd4a18ee7c16c0c0cc49c1d17ec28faedf0e298b382b0b'),
  'cond':('d0f3229c5e3459a529c5f3d669faa2b8ab23ce8bf980b45a32eb0916dbfee51c','765c68ed9777f671b020be143f25fe13e4877fbc02deda0220eebf10aea597f8')
 }
 require((old_id,new_id)==(AGM,new_model) and (fingerprint(raw),fingerprint(ag_scope))==expected[lane],'changed exact separate owner lineage')
 owner=json.loads(raw); o=owner['exact_owner_row']; original=owner['original_membership_payload']
 require(fingerprint(original)==g['distinct_known_exact_duplicate_scope_sha256']==o['expected_membership_sha256'] and
         owner['lane']==lane and owner['packet_sha256']=='f738093993a34e94fc315a9dc337a9910577dc404e378b543649cab0f8c88336'
         and (o['scope'],o['lexeme'],o['sense'],o['old_model'],o['new_model'],o['word'],o['language'],o['expected_F'])==
             (AGS,AGL,ag_sense,AGM,new_model,W,'de',[0.0,30.757981176986345]),'prior pinned scope does not match signed owner reroute')
 before=json.loads(original); after=json.loads(ag_scope)
 changed={k for k in before.keys()|after.keys() if before.get(k)!=after.get(k)}
 require(changed=={'documented_model','first_postroot_formative','owner_model_split_proof_sha256','prior_model_superseded_by_owner'} and
         after['documented_model']==new_model and after['owner_model_split_proof_sha256']==o['proof_sha256'],'other scope evidence changed beyond locked owner model transition')
 require(json.loads(ag_scope)['gloss']==x['original_frozen_exact']['gloss'],'distinct scope semantic witness drift')
 mh,ls,si,la=one(db,'select payload,lexeme_id,sense_id,language from membership where id=?',(S,))
 require(fingerprint(mh)==g['membership_sha256'] and (ls,si,la)==(L,SS,'de'),'protected or changed membership witness')
 require(db.execute('select m.id,b.model_id from membership m join binding b on m.id=b.membership_id where m.lexeme_id=?',(L,)).fetchall()==[(S,M)],'unexpected live lexical scope')
 require(not db.execute('select 1 from residual where id=? and protected=1',(S,)).fetchall(),'protected residual cannot be touched')
 cfg={k:json.loads(v)['lock'] for k,v in db.execute("select id,payload from ipm_source where language='de'")}
 require(cfg[SID]['sha256']==e['source_sha256'],'approved subtitle source lock drift')
 lo,hi,b0=one(db,'select F_lower,F_upper,payload from ipm_lexeme where id=? and word=? and language=?',(L,W,'de')); lex=json.loads(b0)
 source=one(db,'select ipm_lower,ipm_upper,lexical_point_ipm,state,evidence from ipm_lexeme_source where lexeme_id=? and source_id=?',(L,SID))
 ev=json.loads(source[4])
 require(not lex['conflicts'] and not ev['sense_IPM_certified'] and not lex['sense_IPM_certified'] and source[2] is None,'conflict, sense allocation or lexical point is not compatible')
 updates=[]
 def add(t,cols,vals,predicate,keys):
  old=one(db,f'select {",".join(cols)} from {t} where {predicate}',keys)
  if old!=tuple(vals):updates.append(dict(table=t,columns=cols,old=old,new=tuple(vals),where=predicate,keys=keys))
 if e in ev.get('proofs',[]) or e in lex.get('source_evidence',[]):
  require(e in ev.get('proofs',[]) and e in lex.get('source_evidence',[]),'partial or divergent prior replay')
  require(list(source[:2])==lex['IPM'][SID]==e['IPM'],'previous replay source drift')
  for tbl in TABLES:
   q=json.loads(one(db,f'select payload from {tbl} where model=?',(M,))[0]); pq=json.loads(one(db,'select payload from stage643_current_recorded_pool where rank_table=? and model=?',(tbl,M))[0])
   require(q['documented_representative']==L and q[K]==pq['strict_recorded_representative']==L and q['current_recorded_pool_status']==pq['status']=='unique_in_documented_and_current_recorded_pool' and pq['recorded_competitors']==EXT_ROWS and not pq['unbounded_or_overlapping_recorded_competitors'],'prior replay rank no longer exact')
  require(one(db,'select F_lower,F_upper,typed_frequency from binding where membership_id=?',(S,))==(lo,hi,1) and one(db,'select ipm_lower,ipm_upper,state from stage643_membership_ipm where scope=? and source_id=?',(S,SID))==(*e['IPM'],STATE),'partial prior projection')
  return [],dict(already_applied=True,IPM=e['IPM'],F=[lo,hi],applied_rank_mirrors=0)
 require(fingerprint(b0)==g['lexeme_sha256'] and list(source[:2])==lex['IPM'][SID]==BEFORE and source[3]=='bounded_normalized_list_aggregate','unexpected earlier bound or lexical drift')
 require(lex['F']==[lo,hi] and close(lex['F'],x['F_before']) and not lex['typed_frequency'],'input F or typed legacy state drift')
 iv=intersect(lex['IPM'][SID],e['IPM']);require(iv==e['IPM'],'approved spelling upper would change')
 lex['IPM'][SID]=iv; f,cats=recalc(cfg,lex['IPM']); fin=intersect(f,[lo,hi])
 for _,old_constraint in lex.get('legacy_F_constraints',[]):fin=intersect(fin,old_constraint) if fin else None
 require(fin is not None and close(fin,x['F_proposed']) and hi==fin[1] and fin[0]>lo,'F changed outside approved result')
 lex['source_evidence'].append(e);ev['proofs'].append(e);lex.update(F=fin,source_F=f,categories=cats,typed_frequency=True)
 add('ipm_lexeme_source',['ipm_lower','ipm_upper','state','evidence'],[*iv,STATE,canon(ev)],'lexeme_id=? and source_id=?',(L,SID))
 add('ipm_lexeme',['F_lower','F_upper','payload'],[*fin,canon(lex)],'id=?',(L,))
 require(one(db,'select F_lower,F_upper,typed_frequency from binding where membership_id=? and model_id=?',(S,M))==(lo,hi,0),'live binding source F drift')
 add('binding',['F_lower','F_upper','typed_frequency'],[*fin,1],'membership_id=? and model_id=?',(S,M))
 repl=json.loads(one(db,'select payload from stage643_frequency_replay where lexeme_id=?',(L,))[0])
 require(repl['IPM'][SID]==BEFORE and close(repl['F'],[lo,hi]),'frequency projection not synchronized')
 repl.update(IPM=lex['IPM'],F=fin,source_F=f,categories=cats,typed_frequency=True)
 add('stage643_frequency_replay',['payload'],[canon(repl)],'lexeme_id=?',(L,))
 mirror=one(db,'select lexeme_id,ipm_lower,ipm_upper,lexical_point_ipm,state from stage643_membership_ipm where scope=? and source_id=?',(S,SID))
 require(mirror==(L,*source[:2],None,source[3]),'membership IPM projection not synchronized')
 add('stage643_membership_ipm',['ipm_lower','ipm_upper','state'],[*iv,STATE],'scope=? and source_id=?',(S,SID))
 direct=db.execute('select scope,model_id from direct_preferred_model where lexeme_id=?',(L,)).fetchall()
 require(not direct or direct==[(S,M)],'unexpected direct model projection')
 if direct:
  require(one(db,'select F_lower,F_upper from direct_preferred_model where scope=? and lexeme_id=?',(S,L))==(lo,hi),'direct frequency projection not synchronized')
  add('direct_preferred_model',['F_lower','F_upper'],fin,'scope=? and lexeme_id=?',(S,L))
 for tbl in TABLES:
  rd=one(db,f'select payload from {tbl} where model=?',(M,))[0]
  pd=one(db,'select payload from stage643_current_recorded_pool where rank_table=? and model=?',(tbl,M))[0]
  hg=g['mirrors'][tbl];require((fingerprint(rd),fingerprint(pd))==(hg['rank_sha256'],hg['pool_sha256']),'rank/pool witness changed')
  r0=json.loads(rd);p0=json.loads(pd)
  r,_,_=rank_update(r0,{z['lexeme']:(fin,True) if z['lexeme']==L else (z['F'],z['typed_frequency']) for z in r0['documented_candidates']})
  nx=classify(r,{('de',EXT):{'F_upper':UP}}, {})
  require(nx['recorded_competitors']==p0['recorded_competitors']==p0['unbounded_or_overlapping_recorded_competitors']==EXT_ROWS and not nx['unbounded_or_overlapping_recorded_competitors'] and fin[0]>UP,'retained external was lost, narrowed or not strictly beaten')
  require(nx['status']=='unique_in_documented_and_current_recorded_pool' and nx['documented_representative']==nx['strict_recorded_representative']==L and not nx['global_certified'] and not nx['coverage_complete'],'unsafe new certification')
  require(r[K] is None and not r['global_certified'],'unexpected prior certification')
  r.update(current_recorded_pool_status=nx['status'],**{K:L})
  add(tbl,['payload'],[canon(r)],'model=?',(M,))
  add('stage643_current_recorded_pool',['payload'],[canon(nx)],'rank_table=? and model=?',(tbl,M))
 return updates,dict(already_applied=False,IPM=iv,F=fin,applied_rank_mirrors=2,documented_representative=L,new_strict_recorded_representatives=1,global_certifications=0,unchanged_external=EXT,archive_membership_protection_changes=0)
def apply(db,lane):
 db.execute('savepoint stage643_de_interaktion_finite')
 try:
  patches,receipt=plan(db,lane)
  for q in patches:
   t=q['table'];cols=q['columns']; pred=q['where']; keys=q['keys']
   require(one(db,f'select {",".join(cols)} from {t} where {pred}',keys)==q['old'],'transaction source drift')
   assigns=','.join(k+'=?' for k in cols)
   require(db.execute(f'update {t} set {assigns} where {pred}',(*q['new'],*keys)).rowcount==1,'wrong row update count')
  require(not db.execute('pragma foreign_key_check').fetchall(),'foreign key failure')
  db.execute('release stage643_de_interaktion_finite');return receipt,patches
 except BaseException:
  db.execute('rollback to stage643_de_interaktion_finite');db.execute('release stage643_de_interaktion_finite');raise
