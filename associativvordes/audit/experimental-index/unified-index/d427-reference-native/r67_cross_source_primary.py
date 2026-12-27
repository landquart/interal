"""python r67_cross_source_primary.py recovered-r66.sqlite d423-reference.sqlite r67-comparable-source-receipts.json recovered-r67.sqlite"""
import sqlite3,pathlib,shutil,hashlib,sys,json,math
src,ref,fn,dst=sys.argv[1:];assert not pathlib.Path(dst).exists()
sha=lambda f:hashlib.file_digest(open(f,'rb'),'sha256').hexdigest()
assert sha(src)=='79d6a956d1a71436f49c3d664cc6436fd94528a3ceb57e2642174bd6708fd22e'
shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,))
p=json.load(open(fn));s=p['new_sense'];assert s['id']=='01734929-v'
if c.execute('select 1 from exact_target_semantic_source where target=?',(s['id'],)).fetchone() is None:c.execute('insert into exact_target_semantic_source values(?,?,?)',(s['id'],s['pin'],json.dumps(s['words'])))
for q in p['scopes']:
 t,l,w,part=q['t'],q['l'],q['w'],q['pos'];n=q['n'];p0=len(set(q['idx']))/n;z=1.96;low=q['M']*(p0+z*z/(2*n)-z*math.sqrt(p0*(1-p0)/n+z*z/(4*n*n)))/(1+z*z/n)*1e6/q['N'];assert low>=({'n':3,'v':.5}[part])
 c.execute('insert into r64_exact_national_operand values(?,?,?,?,?,?,?)',(t,l,w,part,low,json.dumps(q,sort_keys=True),'Exact sense/part positive. EN uses only original wordforms in rigorously matched documents, NOT full modern XML count nor POS estimates for unlinked documents. IT excludes all documents with ANY flagged foreign passage and uses the larger pre-mask denominator.'));print(l,t,low)
c.execute("update r63_modern_copy_followup set remaining=? where target='03104594-n'",('Both N (copy as reproduced object) and V (reproduce/duplicate) independently passed in English. No English derivative search. French N also passed. Finish French verb status and other national primary/whole-word comparison before any other national expansion.',))
c.execute("insert into r58_syllabe_scope values(?,?,?,?,?)",('06304671-n','it','sillaba','primary_N_and_only_applicable_part_confirmed_no_IT_derivative_search','R67 national scope receipt: actual spoken units/metrical count, not the figurative refusal to say anything. Nouns only for the unit; dividing a word into syllables is an action upon it, not the unit itself.'))
for tab,n in [('current_boundary_eligible_family',142),('current_boundary_model',4087),('current_boundary_entry',8288)]:assert c.execute('select count(*) from '+tab).fetchone()==(n,)
for tab in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+tab+' except select * from main.'+tab).fetchall()
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
c.commit();c.close();print('SHA256',sha(dst))
