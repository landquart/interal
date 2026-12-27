"""python r66_hunt_primary_resolution.py recovered-r65.sqlite d423-reference.sqlite r66-hunt-scope-proof.json recovered-r66.sqlite"""
import sqlite3,pathlib,shutil,hashlib,sys,json,math
src,ref,fn,dst=sys.argv[1:];assert not pathlib.Path(dst).exists()
sha=lambda f:hashlib.file_digest(open(f,'rb'),'sha256').hexdigest()
assert sha(src)=='d5a6f88e6e0791d35fa266e74e2b9648d1c764255c74971d89eb18c4a0db9057'
shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,))
c.executescript("""create table r66_prior_hunt_incomplete_snapshot as select * from r45_hunt_pos_measure where language='es';create table r66_hunt_spanish_original_disposition as select * from r45_hunt_national where language='es';""")
for q in json.load(open(fn)):
 w=q['word'];part,threshold={'cazar':('V',.5),'caza':('N',3)}[w];n=q['n'];p=len(set(q['idx']))/n;z=1.96;low=q['M']*(p+z*z/(2*n)-z*math.sqrt(p*(1-p)/n+z*z/(4*n*n)))/(1+z*z/n)*1e6/q['N'];assert low>=threshold and n==96 and q['N']==265920911 and q['parts']==['f4f0afb0a0996fabab57ee4109d275f8121deb33022c983922ffedde7d8be728','a6fd4c3db3385b057e4998c0418b092da8eedf867a9fb3ea3cd6124bde049104']
 print(w,low)
 c.execute('update r45_hunt_pos_measure set source=?,corpus_N=?,frame_M=?,sample_n=?,positive_k=?,ipm=?,pass_floor=1,proof_json=? where language=? and word=? and pos=?',('full approved ES FineWeb2, two verified original streams',q['N'],q['M'],n,len(set(q['idx'])),low,json.dumps(q,sort_keys=True),'es',w,part))
c.execute("update r45_hunt_national set ruling=? where language='es'",('N caza and V cazar independently exceed their thresholds in the original two-part Spanish corpus for hunting animals. No national derivative needed: do not count cazador as evidence of a third nonfull associative chain. Spanish, French and Italian members of the original R19 three-country derivation route all have full N/V.',))
assert c.execute("select count(*) from r45_hunt_pos_measure where pass_floor=1").fetchone()==(6,)
assert c.execute("select count(*) from current_candidate_source_disposition where latest_disposition='individual_source_sense_review_outstanding'").fetchone()==(16,)
for tab,n in [('current_boundary_eligible_family',142),('current_boundary_model',4087),('current_boundary_entry',8288)]:assert c.execute('select count(*) from '+tab).fetchone()==(n,)
for tab in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+tab+' except select * from main.'+tab).fetchall()
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
c.commit();c.close();print('SHA256',sha(dst))
