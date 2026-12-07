"""One exact lexical floor. plan() is read-only; apply() uses a savepoint. No publication."""
from pathlib import Path
import hashlib,json,math,os,sys
D=Path(__file__).parent
LEGACY=Path(os.environ['INTERAL_PINNED_POS_REPLAY_DIR'])
AF=Path(os.environ['INTERAL_AUTOMATIC_FREQUENCY_DIR'])
P=D/'v122'/'ru-fakt-verified-hermit-lexical-floor-receipt.json'
P_SHA='73ca682cf861e47298d24ae425552657442e89a7f5d28c9c8659e0e83856c590'
M='stage643:model:fac:ru:latin-pivot:factum-nominalization'
L='et11:lexeme:1390'; S='et11:membership:1390'; SS='et11:sense:1390'
SID='ru/hermit_2018_ru_full_lemmatized_pymorphy3_ipm6.json'
W='факт';EXT='фактить';UP=100; EXT_ROWS=[['external',EXT,UP,UP],['external',EXT+'\tverb',UP,UP],['prior:outside_open',None,UP,UP]]
TABLES=('stage643_model_rank','stage643_working_rank')
K='strict_representative_within_documented_and_recorded_residual_pool'
EID='stage643-v122-fakt-exact-nine-noun-inflections-hermit:'+L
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
 x=json.loads(raw);require((x['scope'],x['lexeme'],x['sense'],x['model'],x['source'],x['language'],x['word'])==(S,L,SS,M,SID,'ru',W),'frequency proof identity drift')
 den=x['source_subtotal_denominator']; rows=x['strict_verified_rows']
 require(den==152944432 and {(t['line'],t['form'],t['count']) for t in rows}=={(3940,'факты',3040),(11068,'фактов',967),(13238,'факта',780),(14150,'фактом',723),(25772,'факту',340),(27678,'фактами',310),(28503,'фактам',298),(33953,'фактах',236),(38396,'факте',200)},'wrong approved original forms')
 micros=sum((2*t['count']*10**12+den)//(2*den) for t in rows)
 for t in rows:
  require(t['definitely_inflected_exact_noun'] and t['parsed']==[[W,'NOUN']] and t['deterministic_project_normal_form']==W and (2*t['count']*10**12+den)//(2*den)==t['historical_per_form_integer_micro_IPM'],'exact form is not uniquely verified')
 amount=micros/10**6
 require(amount==x['before_after']['IPM_proposed'][0] and x['replayed_spelling_micro_IPM']/10**6==x['before_after']['IPM'][1]==95.622964,'mismatch with reconstructed approved aggregate')
 e=dict(evidence_id=EID,scope='verified_exact_inflected_lexeme_lower_not_sense',lexeme=L,membership=S,sense=SS,model=M,language='ru',word=W,source=SID,source_sha256=x['source_guards']['approved_sha256'],raw_sha256=x['source_guards']['raw_sha256'],proof_sha256=P_SHA,denominator=den,raw_rows=rows,IPM=[amount,95.622964],sense_IPM_certified=False,lexical_point=False)
 return x,e
def plan(db,lane):
 x,e=proof(); g=x['rank_guards'][lane]
 mh,ls,si,la=one(db,'select payload,lexeme_id,sense_id,language from membership where id=?',(S,))
 require(fingerprint(mh)==g['membership'] and (ls,si,la)==(L,SS,'ru'),'protected or changed membership witness')
 require(db.execute('select m.id,b.model_id from membership m join binding b on m.id=b.membership_id where m.lexeme_id=?',(L,)).fetchall()==[(S,M)],'unexpected live lexical scope')
 require(not db.execute('select 1 from residual where id=? and protected=1',(S,)).fetchall(),'protected residual cannot be touched')
 cfg={k:json.loads(v)['lock'] for k,v in db.execute("select id,payload from ipm_source where language='ru'")}
 require(cfg[SID]['sha256']==e['source_sha256'],'approved subtitle source lock drift')
 lo,hi,b0=one(db,'select F_lower,F_upper,payload from ipm_lexeme where id=? and word=? and language=?',(L,W,'ru')); lex=json.loads(b0)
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
   require(q['documented_representative']==L and q[K] is None and q['current_recorded_pool_status']==pq['status']=='recorded_competitor_not_strictly_bounded' and pq['recorded_competitors']==EXT_ROWS,'prior replay rank no longer exact')
  require(one(db,'select F_lower,F_upper,typed_frequency from binding where membership_id=?',(S,))==(lo,hi,1) and one(db,'select ipm_lower,ipm_upper,state from stage643_membership_ipm where scope=? and source_id=?',(S,SID))==(*e['IPM'],STATE),'partial prior projection')
  return [],dict(already_applied=True,IPM=e['IPM'],F=[lo,hi],applied_rank_mirrors=0)
 require(fingerprint(b0)==g['lexeme'] and list(source[:2])==lex['IPM'][SID]==x['before_after']['IPM'] and source[3]=='bounded_interval','unexpected earlier bound or lexical drift')
 require(lex['F']==[lo,hi] and close(lex['F'],x['before_after']['F']) and lex['typed_frequency'],'input F or typed legacy state drift')
 iv=intersect(lex['IPM'][SID],e['IPM']);require(iv==e['IPM'],'approved spelling upper would change')
 lex['IPM'][SID]=iv; f,cats=recalc(cfg,lex['IPM']); fin=intersect(f,[lo,hi])
 for _,old_constraint in lex.get('legacy_F_constraints',[]):fin=intersect(fin,old_constraint) if fin else None
 require(fin is not None and close(fin,x['before_after']['F_proposed']) and hi==fin[1] and fin[0]>lo,'F changed outside approved result')
 lex['source_evidence'].append(e);ev['proofs'].append(e);lex.update(F=fin,source_F=f,categories=cats)
 add('ipm_lexeme_source',['ipm_lower','ipm_upper','state','evidence'],[*iv,STATE,canon(ev)],'lexeme_id=? and source_id=?',(L,SID))
 add('ipm_lexeme',['F_lower','F_upper','payload'],[*fin,canon(lex)],'id=?',(L,))
 require(one(db,'select F_lower,F_upper,typed_frequency from binding where membership_id=? and model_id=?',(S,M))==(lo,hi,1),'live binding source F drift')
 add('binding',['F_lower','F_upper'],fin,'membership_id=? and model_id=?',(S,M))
 repl=json.loads(one(db,'select payload from stage643_frequency_replay where lexeme_id=?',(L,))[0])
 require(repl['IPM'][SID]==x['before_after']['IPM'] and close(repl['F'],[lo,hi]),'frequency projection not synchronized')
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
  hg=g['mirrors'][tbl];require((fingerprint(rd),fingerprint(pd))==(hg['rank'],hg['pool']),'rank/pool witness changed')
  r0=json.loads(rd);p0=json.loads(pd)
  r,_,_=rank_update(r0,{z['lexeme']:(fin,True) if z['lexeme']==L else (z['F'],z['typed_frequency']) for z in r0['documented_candidates']})
  nx=classify(r,{('ru',EXT):{'F_upper':UP}}, {})
  require(nx['recorded_competitors']==nx['unbounded_or_overlapping_recorded_competitors']==p0['recorded_competitors']==EXT_ROWS,'retained external was lost or narrowed')
  require(nx['status']=='recorded_competitor_not_strictly_bounded' and nx['documented_representative']==L and nx['strict_recorded_representative'] is None and not nx['global_certified'] and not nx['coverage_complete'],'unsafe new certification')
  r.update(current_recorded_pool_status=nx['status']); require(r[K] is None and not r['global_certified'],'rank promoted incompletely')
  add(tbl,['payload'],[canon(r)],'model=?',(M,))
  add('stage643_current_recorded_pool',['payload'],[canon(nx)],'rank_table=? and model=?',(tbl,M))
 return updates,dict(already_applied=False,IPM=iv,F=fin,applied_rank_mirrors=2,new_documented_representative=L,new_strict_recorded_representatives=0,global_certifications=0,unchanged_external=EXT,archive_membership_protection_changes=0)
def apply(db,lane):
 db.execute('savepoint stage643_v122_fakt')
 try:
  patches,receipt=plan(db,lane)
  for q in patches:
   t=q['table'];cols=q['columns']; pred=q['where']; keys=q['keys']
   require(one(db,f'select {",".join(cols)} from {t} where {pred}',keys)==q['old'],'transaction source drift')
   assigns=','.join(k+'=?' for k in cols)
   require(db.execute(f'update {t} set {assigns} where {pred}',(*q['new'],*keys)).rowcount==1,'wrong row update count')
  require(not db.execute('pragma foreign_key_check').fetchall(),'foreign key failure')
  db.execute('release stage643_v122_fakt');return receipt,patches
 except BaseException:
  db.execute('rollback to stage643_v122_fakt');db.execute('release stage643_v122_fakt');raise
