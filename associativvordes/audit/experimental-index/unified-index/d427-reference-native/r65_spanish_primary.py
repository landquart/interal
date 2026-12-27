"""python r65_spanish_primary.py recovered-r64.sqlite d423-reference.sqlite r65-es-firstpart-proof.json recovered-r65.sqlite"""
import sqlite3,pathlib,shutil,hashlib,sys,json,math
src,ref,fn,dst=sys.argv[1:];assert not pathlib.Path(dst).exists()
sha=lambda f:hashlib.file_digest(open(f,'rb'),'sha256').hexdigest()
assert sha(src)=='fcef31b86801440278612fa2ff6b35d052852969da3b17d0848237dee36b37b6'
shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,))
for q in json.load(open(fn)):
 w=q['word'];n=q['n'];p=len(set(q['idx']))/n;z=1.96;low=q['M']*(p+z*z/(2*n)-z*math.sqrt(p*(1-p)/n+z*z/(4*n*n)))/(1+z*z/n)*1e6/q['N'];assert low>=3 and n==96 and q['N']==265920911 and q['part_sha']=='f4f0afb0a0996fabab57ee4109d275f8121deb33022c983922ffedde7d8be728'
 print(w,'lower bound',low)
 if w=='causa':
  c.execute('insert into r64_exact_national_operand values(?,?,?,?,?,?,?)',('07326557-n','es',w,'n',low,json.dumps(q,sort_keys=True),'Exact causal origin; not a legal case, verb causes, crusade or justification. Only complete verified original source part 1 in numerator, denominator both source parts. Other causation family/POS gates not inferred.'));continue
 assert w=='pulmón';t='05387544-n';f='candidate:la:pulmo:PWN30:'+t;l='es';mid='r65:primary:es:pulmón:lung';note='Complete anatomical primary noun assessed in R65. Organ sense confirmed; green lungs, idiom a pulmón and cooking/offspring cases not assumed. No applicable independent verb meaning this bodily organ. Do not select Spanish derivatives for this chain.'
 assert c.execute('select state from national_derivative_gate where family_id=? and lang=?',(f,l)).fetchone()==('verify_primary_first',)
 c.execute("update national_derivative_gate set state='full_primary_skip',reason=? where family_id=? and lang=?",(note,f,l));c.execute('update r54_lung_country set decision=? where family=? and lang=?',(note,f,l))
 c.execute('insert or ignore into candidate_frequency_work_order values(?,?,?)',(f,l,w));c.execute("insert into history(id,family,language,lexeme,word,pos,sense,gloss,role,disposition) values(?,?,?,?,?,'noun',?,?,'primary','verified_primary_scope')",(mid,f,l,'R65:es:pulmón',w,'PWN30:'+t,'лёгкое как орган дыхания'))
 c.execute('insert into primary_operand_scope values(?,?,?,?,?)',(mid,f,l,t,'n'));c.execute('insert into recovery_primary_receipt values(?,?,?,?,?,?,?,?)',(mid,f,l,w,t,'ES FineWeb2 pinned part 1 numerator; conservative both-part denominator',low,q['address_sha']));c.execute('insert into r54_lung_scope values(?,?,?,?)',(l,w,json.dumps(q,sort_keys=True,ensure_ascii=False),mid))
assert c.execute("select count(*) from membership_register where family='candidate:la:pulmo:PWN30:05387544-n' and kind='primary'").fetchone()==(3,)
assert not c.execute("select 1 from membership_register where family='candidate:la:pulmo:PWN30:05387544-n' and language='es' and kind='binding'").fetchone()
for tab,n in [('current_boundary_eligible_family',142),('current_boundary_model',4087),('current_boundary_entry',8288)]:assert c.execute('select count(*) from '+tab).fetchone()==(n,)
for tab in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+tab+' except select * from main.'+tab).fetchall()
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
c.commit();c.close();print('SHA256',sha(dst))
