"""Three exact approved corpus proofs. plan() is read-only; apply() uses a savepoint. No publication."""
from pathlib import Path
import hashlib,json,math,os,sys
D=Path(__file__).parent
LEGACY=Path(os.environ['INTERAL_PINNED_POS_REPLAY_DIR'])
AF=Path(os.environ['INTERAL_AUTOMATIC_FREQUENCY_DIR'])
P=D/'ru-avtomobil-verified-mobilis-three-source-receipt.json'
P_SHA='e41d34c1031d75a3c6caa94f45f5b9d326b8acf31d2127c069f31bee480bb5e6'
M='stage643:model:mov:ru:latin-pivot:mobilis'
L='et11:lexeme:815'; S='et11:membership:815'; SS='et11:sense:815'
SID='ru/hermit_2018_ru_full_lemmatized_pymorphy3_ipm6.json'
W='автомобиль';EXT='мебель';UP=64.37077673380253; EXT_ROWS=[['external',EXT+'\tnoun',UP,UP]]
TABLES=('stage643_model_rank','stage643_working_rank')
K='strict_representative_within_documented_and_recorded_residual_pool'
EID='stage643-v123-mobilis-three-source:'+L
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
Q='et11:lexeme:2078'
AFTER='unique_in_documented_and_current_recorded_pool'
PS='dictionary_supported_POS_lexical_point'
def proof():
 raw=P.read_bytes();require(fingerprint(raw)==P_SHA,'frequency proof lock')
 x=json.loads(raw);require((x['scope'],x['lexeme'],x['sense'],x['model'],x['language'],x['word'])==(S,L,SS,M,'ru',W),'frequency proof identity drift')
 require(x['cross_family_archive_duplicate_2078_is_quarantined_not_live_and_forbidden_to_modify'],'archival sibling scope guard')
 evidence={}
 expected={'ru/hermit_2018_ru_full_lemmatized_pymorphy3_ipm6.json':(152944432,4205,[27.493648,50.953149],False),
           'ru/rnc-orig.out.lpos-clean2-biwt.cleaned_ipm6.json':(64241339,13213,[205.677531,205.677531],True),
           'ru/ruwac.out.gz.lpos-clean2-biwt.cleaned_recommended_min100_ipm6.json':(1464816263,335115,[228.776133,228.776133],True)}
 for r in x['source_evidence']:
  k=r['source'];den,n,iv,point=expected[k]
  require(k not in evidence and not r['sense_IPM_certified'] and (r['denominator'],r['IPM'],r['point'])==(den,iv,point) and r['before_IPM']==[0,iv[1]],'invalid source-local proof')
  if point:
   [a]=r['raw_rows'];require(a[1]==W and a[2]==('s' if 'rnc-orig' in k else 'n') and a[3]==n and int((2*n*10**12+den)//(2*den))/10**6==iv[0],'nonmatching raw lemma count')
  else:
   rs=r['raw_rows'];require(len(rs)==9 and sum(z['count'] for z in rs)==n and all(z['form']!=W and z['parsed']==[[W,'NOUN']] and z['deterministic_project_normal_form']==W for z in rs),'nonnative or whole lemma form')
   require(sum((2*z['count']*10**12+den)//(2*den) for z in rs)/10**6==iv[0],'broken wordform rounding')
  evidence[k]=dict(evidence_id=EID+k,scope=r['scope'],lexeme=L,membership=S,sense=SS,model=M,language='ru',word=W,source=k,
                   source_sha256=r['approved_sha256'],raw_sha256=r['raw_sha256'],proof_sha256=P_SHA,denominator=den,
                   raw_rows=r['raw_rows'],IPM=iv,sense_IPM_certified=False,lexical_point=point)
 require(evidence.keys()==expected.keys(),'source inventory drift')
 return x,evidence
def plan(db,lane):
 x,es=proof();g=x['rank_guards'][lane]
 mh,ls,si,la=one(db,'select payload,lexeme_id,sense_id,language from membership where id=?',(S,))
 require(fingerprint(mh)==g['membership'] and (ls,si,la)==(L,SS,'ru'),'protected or changed membership witness')
 require(db.execute('select m.id,b.model_id from membership m join binding b on m.id=b.membership_id where m.lexeme_id=?',(L,)).fetchall()==[(S,M)],'unexpected live lexical scope')
 require(db.execute('select id from lexical_identity where language="ru" and word=?',(W,)).fetchall()==[(L,)],'other live lexical identity')
 require(not db.execute('select 1 from membership where lexeme_id=?',(Q,)).fetchall(),'quarantined lexeme active')
 require(fingerprint(one(db,'select payload from ipm_lexeme where id=?',(Q,))[0])==g['quarantined_historical_IPM_row_unchanged_sha256'],'quarantined lexeme changed')
 require(not db.execute('select 1 from residual where id=? and protected=1',(S,)).fetchall(),'protected residual cannot be touched')
 cfg={k:json.loads(v)['lock'] for k,v in db.execute("select id,payload from ipm_source where language='ru'")}
 lo,hi,b0=one(db,'select F_lower,F_upper,payload from ipm_lexeme where id=? and word=? and language=?',(L,W,'ru'));lex=json.loads(b0)
 require(not lex['conflicts'] and not lex['sense_IPM_certified'],'unresolved IPM conflict')
 updates=[];states={}; evidences={}; assigned={}
 def add(t,cols,vals,predicate,keys):
  old=one(db,f'select {",".join(cols)} from {t} where {predicate}',keys)
  if old!=tuple(vals):updates.append(dict(table=t,columns=cols,old=old,new=tuple(vals),where=predicate,keys=keys))
 for k,e in sorted(es.items()):
  require(cfg[k]['sha256']==e['source_sha256'],'approved source lock drift')
  a=one(db,'select ipm_lower,ipm_upper,lexical_point_ipm,state,evidence from ipm_lexeme_source where lexeme_id=? and source_id=?',(L,k));ev=json.loads(a[4])
  require(not ev['sense_IPM_certified'],'prior sense allocation')
  require(one(db,'select observed_ipm from ipm_spelling where source_id=? and language="ru" and word=?',(k,W))==(e['IPM'][1],),'approved spelling control drift')
  states[k]=a;evidences[k]=ev; assigned[k]=e in ev.get('proofs',[]) or e in lex.get('source_evidence',[])
 if any(assigned.values()):
  require(all(assigned.values()) and close(lex['F'],x['F_proposed']),'partial or divergent replay')
  for k,e in es.items():
   a=states[k];ev=evidences[k]; pt=e['IPM'][0] if e['lexical_point'] else None; st=PS if e['lexical_point'] else STATE
   require(e in ev.get('proofs',[]) and e in lex.get('source_evidence',[]) and a[:4]==(*e['IPM'],pt,st),'replay typed evidence drift')
   require(one(db,'select ipm_lower,ipm_upper,lexical_point_ipm,state from stage643_membership_ipm where scope=? and source_id=?',(S,k))==a[:4],'replay membership mirror drift')
  require(one(db,'select F_lower,F_upper,typed_frequency from binding where membership_id=?',(S,))==(lo,hi,1),'replay binding drift')
  for t in TABLES:
   q=json.loads(one(db,f'select payload from {t} where model=?',(M,))[0]); pq=json.loads(one(db,'select payload from stage643_current_recorded_pool where rank_table=? and model=?',(t,M))[0])
   require(q['documented_representative']==q[K]==pq['strict_recorded_representative']==L and q['current_recorded_pool_status']==pq['status']==AFTER and pq['recorded_competitors']==EXT_ROWS and not pq['unbounded_or_overlapping_recorded_competitors'] and not pq['coverage_complete'] and not pq['global_certified'],'prior replay rank no longer exact')
  return [],dict(already_applied=True,F=[lo,hi],applied_rank_mirrors=0)
 require(fingerprint(b0)==g['lexeme'] and close(lex['F'],x['F']) and not lex['typed_frequency'],'legacy frequency preimage drift')
 before=dict(lex['IPM'])
 for k,e in sorted(es.items()):
  a=states[k];ev=evidences[k];require(a[:4]==(*before[k],None,'bounded_interval') and before[k]==[0,e['IPM'][1]],'source interval drift')
  iv=intersect(before[k],e['IPM']);require(iv==e['IPM'],'approved spelling upper would change')
  pt=iv[0] if e['lexical_point'] else None;st=PS if e['lexical_point'] else STATE
  lex['IPM'][k]=iv;lex['source_evidence'].append(e);ev['proofs'].append(e)
  add('ipm_lexeme_source',['ipm_lower','ipm_upper','lexical_point_ipm','state','evidence'],[*iv,pt,st,canon(ev)],'lexeme_id=? and source_id=?',(L,k))
  require(one(db,'select lexeme_id,ipm_lower,ipm_upper,lexical_point_ipm,state from stage643_membership_ipm where scope=? and source_id=?',(S,k))==(L,*a[:4]),'membership IPM mirror drift')
  add('stage643_membership_ipm',['ipm_lower','ipm_upper','lexical_point_ipm','state'],[*iv,pt,st],'scope=? and source_id=?',(S,k))
 f,cats=recalc(cfg,lex['IPM']);fin=intersect(f,[lo,hi])
 for _,old_constraint in lex.get('legacy_F_constraints',[]):fin=intersect(fin,old_constraint) if fin else None
 require(fin is not None and close(fin,x['F_proposed']) and hi==fin[1] and fin[0]>x['admitted_incumbent_upper']>UP,'unsafe F calculation')
 lex.update(F=fin,source_F=f,categories=cats,typed_frequency=True)
 add('ipm_lexeme',['F_lower','F_upper','payload'],[*fin,canon(lex)],'id=?',(L,))
 require(one(db,'select F_lower,F_upper,typed_frequency from binding where membership_id=? and model_id=?',(S,M))==(lo,hi,0),'live binding source F drift')
 add('binding',['F_lower','F_upper','typed_frequency'],[*fin,1],'membership_id=? and model_id=?',(S,M))
 repl=json.loads(one(db,'select payload from stage643_frequency_replay where lexeme_id=?',(L,))[0]);require(repl['IPM']==before and close(repl['F'],[lo,hi]),'frequency projection not synchronized')
 repl.update(IPM=lex['IPM'],F=fin,source_F=f,categories=cats,typed_frequency=True)
 add('stage643_frequency_replay',['payload'],[canon(repl)],'lexeme_id=?',(L,))
 direct=db.execute('select scope,model_id from direct_preferred_model where lexeme_id=?',(L,)).fetchall()
 require(not direct or direct==[(S,M)],'unexpected direct model projection')
 if direct:
  require(one(db,'select F_lower,F_upper from direct_preferred_model where scope=? and lexeme_id=?',(S,L))==(lo,hi),'direct frequency projection drift')
  add('direct_preferred_model',['F_lower','F_upper'],fin,'scope=? and lexeme_id=?',(S,L))
 for tbl in TABLES:
  rd=one(db,f'select payload from {tbl} where model=?',(M,))[0];pd=one(db,'select payload from stage643_current_recorded_pool where rank_table=? and model=?',(tbl,M))[0]
  hg=g['mirrors'][tbl];require((fingerprint(rd),fingerprint(pd))==(hg['rank'],hg['pool']),'rank/pool witness changed')
  r0=json.loads(rd);p0=json.loads(pd)
  r,_,_=rank_update(r0,{z['lexeme']:(fin,True) if z['lexeme']==L else (z['F'],z['typed_frequency']) for z in r0['documented_candidates']})
  nx=classify(r,{('ru',EXT):{'F_upper':UP}}, {})
  require(nx['recorded_competitors']==p0['recorded_competitors']==hg['literal_recorded_competitors']==EXT_ROWS and nx['unbounded_or_overlapping_recorded_competitors']==[],'retained external was lost or narrowed')
  require(nx['status']==AFTER and nx['documented_representative']==nx['strict_recorded_representative']==L and not nx['global_certified'] and not nx['coverage_complete'],'unsafe local certification')
  r.update({'current_recorded_pool_status':AFTER,K:L});require(not r['global_certified'] and not r['coverage_complete'],'rank promoted globally')
  add(tbl,['payload'],[canon(r)],'model=?',(M,));add('stage643_current_recorded_pool',['payload'],[canon(nx)],'rank_table=? and model=?',(tbl,M))
 return updates,dict(already_applied=False,IPM=lex['IPM'],F=fin,applied_rank_mirrors=2,new_documented_representative=L,new_strict_recorded_representatives=1,global_certifications=0,unchanged_external=EXT,archive_membership_protection_changes=0)
def apply(db,lane):
 db.execute('savepoint stage643_v123_avtomobil')
 try:
  patches,receipt=plan(db,lane)
  for q in patches:
   t=q['table'];cols=q['columns']; pred=q['where']; keys=q['keys']
   require(one(db,f'select {",".join(cols)} from {t} where {pred}',keys)==q['old'],'transaction source drift')
   assigns=','.join(k+'=?' for k in cols)
   require(db.execute(f'update {t} set {assigns} where {pred}',(*q['new'],*keys)).rowcount==1,'wrong row update count')
  require(not db.execute('pragma foreign_key_check').fetchall(),'foreign key failure')
  db.execute('release stage643_v123_avtomobil');return receipt,patches
 except BaseException:
  db.execute('rollback to stage643_v123_avtomobil');db.execute('release stage643_v123_avtomobil');raise
