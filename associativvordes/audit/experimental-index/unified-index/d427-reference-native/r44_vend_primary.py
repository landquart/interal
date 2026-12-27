"""python r44_vend_primary.py recovered-r43.sqlite d423-reference.sqlite recovered-r44.sqlite"""
import sqlite3,pathlib,shutil,hashlib,sys,json,math
src,ref,dst=sys.argv[1:];assert not pathlib.Path(dst).exists()
sha=lambda f:hashlib.file_digest(open(f,'rb'),'sha256').hexdigest()
assert sha(src)=='c557b4509747b7145287c1cd30eecf8b6c08eec09af34464d781bbcd3382e463'
shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,))
t='02242464-v';f='candidate:la:vendere:PWN30:'+t
c.executescript('create table r44_vente_venta_decision(id text primary key,source text,attested_path text,gloss_bound text,principle text) without rowid')
for l,w,cas,measured,source,path in [
 ('fr','vente','FMC_401_final_blocks',5.8850,'https://www.dictionnaire-academie.fr/article/A9V0383','Latin vendere > participle venditus > substantivized vendita > French vente (senses 1–2). National vend-/vent- retains stem; -t- is not an independently evidenced modern lexical suffix for forming this noun.'),
 ('es','venta','Spanish_FineWeb2_part1_full_denominator',11.0788,'https://dle.rae.es/venta','Latin venditum, plural vendita > Spanish venta, same sale root as vender; national vend-/vent- pair is documented in this lexical pathway, not inferred from spelling in arbitrary words.')]:
 role,old,proof,low=c.execute("select role,primary_member,proof,lower_ipm from r39_pos_scope where family=? and lang=? and lemma=? and pos='N'",(f,l,w)).fetchone();assert old is None and role=='sense_frequency_proven_national_morpheme_class_not_counted_yet'
 p=json.loads(proof);assert p['word']==w and p['pos']=='N' and p['threshold']==3 and p['target']==t
 m,n,k,N,L=[p[x] for x in ('M','n','k','N','maximum_lost')];z=1.96;v=k/n;check=(m*(v+z*z/(2*n)-z*math.sqrt(v*(1-v)/n+z*z/(4*n*n)))/(1+z*z/n)-L)*1e6/N
 assert abs(check-low)<1e-10 and low>=3 and abs(low-measured)<0.00006
 key='r44:primary:'+l+':'+w+':sale:n';meaning='продажа: передача товара, имущества или услуги за плату; не омоним, не иное метонимическое значение'
 c.execute("insert into history(id,family,language,lexeme,word,pos,sense,gloss,role,disposition) values(?,?,?,?,?,'noun',?,?,'primary','verified_primary_scope')",(key,f,l,'R39:'+l+':'+w+':noun',w,'R39:'+l+':'+w+':noun:selling',meaning))
 c.execute('insert into primary_operand_scope values(?,?,?,?,?)',(key,f,l,t,'n'));c.execute('insert into recovery_primary_receipt values(?,?,?,?,?,?,?,?)',(key,f,l,w,t,cas,low,p['address_hash']))
 c.execute('insert into r44_vente_venta_decision values(?,?,?,?,?)',(key,source,path,meaning,'Methodology pp26–28 + owner clarification: a historical grammatical form without a separately demonstrated lexical affix is eligible if the national correspondence, exact sense and POS-specific frequency meet all criteria. No decision about unrelated words or normative root spelling.'))
 c.execute("update r39_pos_scope set role='verified_primary',primary_member=? where family=? and lang=? and lemma=? and pos='N'",(key,f,l,w))
 c.execute("update r39_country_status set status='full_primary_N_and_V_do_not_count_associative_chain',evidence=evidence || ? where family=? and lang=?",(' R44: N and V both now accepted independently; no contribution to the count of non-full chains.',f,l))
assert c.execute("select count(*) from membership_register where family=? and kind='primary' and active=1",(f,)).fetchone()==(5,)
assert c.execute("select count(*) from membership_register where family=? and kind='binding' and active=1",(f,)).fetchone()==(4,)
assert c.execute("select role,primary_member from r39_pos_scope where family=? and lemma='vendita' and pos='N'",(f,)).fetchone()==('verified_suffixed_derived_action_noun',None)
assert c.execute("select count(*) from r39_country_status where family=? and status='not_full_primary_with_confirmed_derivative'",(f,)).fetchone()==(4,)
assert c.execute("select count(*) from history h join current_boundary_eligible_family f on f.id=h.family where h.role='primary'").fetchone()==(186,)
for tab,n in [('current_boundary_eligible_family',139),('current_boundary_model',4076),('current_boundary_entry',8273)]:assert c.execute('select count(*) from '+tab).fetchone()==(n,)
for tab in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+tab+' except select * from main.'+tab).fetchall()
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
c.commit();c.close();print('SHA256',sha(dst))
