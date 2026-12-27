"""python r61_family_extensions.py recovered-r60.sqlite d423-reference.sqlite r61-gated-evidence.json recovered-r61.sqlite"""
import sqlite3,pathlib,shutil,hashlib,sys,json
src,ref,fn,dst=sys.argv[1:];assert not pathlib.Path(dst).exists()
sha=lambda f:hashlib.file_digest(open(f,'rb'),'sha256').hexdigest()
assert sha(src)=='2329e572967733ce0e46ae46777dfc15abb95b124c0c5d55d1e92f65a9c72ce2'
shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,))
p=json.load(open(fn));assert p['aggregate']['total']==126
c.executescript("""create table r61_member_proofs(member text primary key references entry,source_rows text,frequency_witness_count int,lowest_list real,highest_list real) without rowid;
create table r61_orchestra_decisions(lang text primary key,word text,form_pass int,scope_witness text) without rowid;""")
cases=[('ru','пульмонолог','пульмонология','-лог','врач, специализирующийся на заболеваниях органов дыхания','RuWordNet:144301-N-681296; hypernym 144301-N→1045-N (ВРАЧ). Evidence is not merely a similar occupational label.','pulmon-'),('it','minaccioso','minaccia','-oso','угрожающий, выражающий или содержащий угрозу','https://www.treccani.it/vocabolario/minaccioso_%28Sinonimi-e-Contrari%29/ ; explicit derivation from minaccia.','men-/min-')]
for l,w,base,part,gl,url,root in cases:
 e=[x for x in p['samples'] if x['language']==l and x['related']==w];assert e;f=e[0]['family']
 assert c.execute('select state from national_derivative_gate where family_id=? and lang=?',(f,l)).fetchone()==('not_full_proved',)
 assert not c.execute('select 1 from membership_register where family=? and language=? and word=?',(f,l,w)).fetchone()
 cnt,lo,hi=c.execute('select count(*),min(ipm),max(ipm) from r47_frequency_hit where lang=? and actual_form=?',(l,w)).fetchone();assert cnt>0 and hi>0
 mid='r61:member:'+l+':'+w;md='r61:model:'+l+':'+part;c.execute('insert into model values(?,?,?)',(md,f,l));c.execute('insert into entry values(?,?,?,?,?,?,?,?,?,?)',(mid,md,'R61:'+l+':'+w,'R61:'+l+':'+w+':sense',w,gl,url,md,part,json.dumps([root,w],ensure_ascii=False)))
 c.execute('insert or ignore into candidate_frequency_work_order values(?,?,?)',(f,l,w));c.execute('insert into r61_member_proofs values(?,?,?,?,?)',(mid,json.dumps(e,ensure_ascii=False,sort_keys=True),cnt,lo,hi))
# No duplicate derivative for primaries returned by morphology search.
assert c.execute("select distinct kind from membership_register where family='candidate:la:vendere:PWN30:02242464-v' and language='it' and word='vendere'").fetchall()==[('primary',)]
refs=dict(en='PWN3 08248157-n: group of instrumentalists including string players.',de='https://www.berliner-philharmoniker.de/ueber-uns/orchester/musikerinnen/ ; national named orchestra and actual musicians including both violin sections and lower strings.',fr='https://drop.philharmoniedeparis.fr/CMDP/Orchestre-de-Paris/2020-2021/Berlioz-Symphonie-Passion/Berlioz-Symphonie-Fantastique.pdf#page=21 ; French orchestra in this sense includes the string section.',es='orquesta; not a formal vote against comparison word orchestr.',it='https://www.treccani.it/enciclopedia/orchestra/ ; standard orchestra including strings, distinct from use for jazz/dance groups.',ru='https://nfor.ru/orkestr/sostav-orkestra/ ; national reference labels body of musical players including violinists, not orchestra pit.')
for l,w,passed in c.execute("select lang,national_word,passed_form from r37_six_language_test where target='08248157-n'"):c.execute('insert into r61_orchestra_decisions values(?,?,?,?)',(l,w,passed,refs[l]))
assert c.execute('select sum(form_pass) from r61_orchestra_decisions').fetchone()==(5,)
v='current_candidate_source_disposition';before=c.execute("select sql from sqlite_master where name=?",(v,)).fetchone()[0];c.execute(before.replace(v,'r58_current_source_status',1));c.execute('drop view '+v)
c.execute("create view current_candidate_source_disposition as select p.target_synset,p.donor_language,p.donor_form,p.source_ids,p.r20,p.disposition,p.current_disposition,p.stage1_disposition,case when p.latest_disposition='individual_source_sense_review_outstanding' and p.target_synset='08248157-n' and p.donor_form='ὀρχήστρα' then 'R61_instrumental_ensemble_with_strings_whole_word_type3' else p.latest_disposition end latest_disposition from r58_current_source_status p")
assert c.execute("select count(*) from current_candidate_source_disposition where latest_disposition='individual_source_sense_review_outstanding'").fetchone()==(21,)
for tab,n in [('current_boundary_eligible_family',141),('current_boundary_model',4083),('current_boundary_entry',8284)]:assert c.execute('select count(*) from '+tab).fetchone()==(n,)
for tab in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+tab+' except select * from main.'+tab).fetchall()
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
c.commit();c.close();print('SHA256',sha(dst))
