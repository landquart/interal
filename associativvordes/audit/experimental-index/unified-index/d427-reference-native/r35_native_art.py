"""python r35_native_art.py recovered-r34.sqlite d423-reference.sqlite r35-art-proof.json recovered-r35.sqlite"""
import sqlite3,pathlib,shutil,hashlib,sys,json,math
src,ref,proof,dst=sys.argv[1:];assert not pathlib.Path(dst).exists()
assert hashlib.file_digest(open(src,'rb'),'sha256').hexdigest()=='e6486695c7e91dff4f8acb2a70002a056cfdd21405a4c04198efdf98aa26f454'
r=json.load(open(proof));t='02743547-n';f='candidate:la:ars:PWN30:'+t;scope='искусство как совокупность художественных произведений (не умение и не сам процесс творчества)'
assert r['target']==t and len(r['french_401_manifest_verified_blocks'])==401
shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,))
assert not c.execute("select 1 from family where form in ('ars','art')").fetchone()
c.execute('insert into candidate_method_preflight values(?,?,?,?)',(f,'Методология с.23–29, 39, 52 (Artifact/Artifactu), 109 -ist. Artifact and artist are different words, not authority to assume this collective works sense. Six ordinary direct words art/Kunst/art/arte/arte/искусство do not pass 5/6 in a single spelling: 3-letter art must match exactly. Four Latin-derived national nouns do not alone establish inherited IE representation.','D423: no independent family art or ars. Existing fac evidence must not be moved; R32 identifies suffix in artist and keeps it out as a new root.','proceed'))
c.execute('insert into root_boundary_gate values(?,?,?,?,?,?)',(f,'art',scope,'https://cld.bbaw.de/lemma/lat/ars; Duden Artothek etymology; Treccani arte.','pass','The Latin direct donor artem is the accusative of ars, genitive artis. The span art- strips inflection only; the letters rt do not demonstrate any lexical Interal affix. National art/arte preserve r-t; do not identify unrelated target readings by spelling. This is a research handle, not a normative spelling vote.'))
for row in r['scope_floors']:
 c.execute('insert into candidate_frequency_work_order values(?,?,?)',(f,row['language'],row['lemma']))
assert {v['language'] for v in r['scope_floors']}=={'en','fr','es','it'}
for v in r['scope_floors']:
 n,k,M,N,loss=[v[w] for w in ('n','positive_k','frame_M','corpus_N','maximum_lost')];p=k/n;z=1.96;low=(M*(p+z*z/(2*n)-z*math.sqrt(p*(1-p)/n+z*z/(4*n*n)))/(1+z*z/n)-loss)*1e6/N
 assert n==64 and n>=k==len(v['strict_positive_indices']) and abs(v['lower_ipm']-low)<1e-10 and low>=3
de=r['german_lexical_counts_not_sense_counts'];assert de['Artothek'][:2]==[1,'0.021664'] and de['Art'][:2]==[13198,'285.921988']
c.execute('insert into family values(?,?,?,?)',(f,'art',scope,'R35 potential hybrid per methodology p24; working span not a normative choice'))
c.executescript("""
create table r35_family_profile(family text primary key references family,target text references exact_target_semantic_source,status text,applicable_pos text,stage text) without rowid;
create table r35_family_national_status(family text references r35_family_profile,lang text,primary_id text,derivative_entry text references entry,stage text not null,source text not null,primary key(family,lang)) without rowid;
""")
c.execute('insert into r35_family_profile values(?,?,?,?,?)',(f,t,'potential_hybrid','noun_only','Collective products of creativity. Making works is the distinct verbal activity; nouns naming a skill or an individual profession are not these works. No normative adoption, associativity or derivative ranking.'))
urls={'en':'PWN30:02743547-n; https://de.langenscheidt.com/englisch-deutsch/art','fr':'https://www.larousse.fr/dictionnaires/francais/art/5509 (sens 6)','es':'https://www.fbbva.es/diccionario/?lema=arte (conjunto de obras)','it':'https://www.treccani.it/vocabolario/arte_res-88041b36-adad-11eb-94e0-00271042e8d9/'}
sources={'en':'EMC','fr':'FMC:401_verified_blocks','it':'INC','es':'Spanish_FineWeb2'}
for v in sorted(r['scope_floors'],key=lambda x:x['language']):
 l,w=v['language'],v['lemma'];mid='r35:primary:'+l+':artworks';c.execute("insert into history(id,family,language,lexeme,word,pos,sense,gloss,role,disposition) values(?,?,?,?,?,'noun',?,?,'primary','verified_primary_scope')",(mid,f,l,urls[l],w,t,scope))
 c.execute('insert into primary_operand_scope values(?,?,?,?,?)',(mid,f,l,t,'n'));c.execute('insert into recovery_primary_receipt values(?,?,?,?,?,?,?,?)',(mid,f,l,w,t,sources[l],v['lower_ipm'],v['address_hash']))
 c.execute('insert into r35_family_national_status values(?,?,?,?,?,?)',(f,l,mid,None,'full_primary_do_not_count_national_associative_chain',urls[l]+'; '+v['address_hash']))
model='r35:model:de:art:thek';member='r35:binding:de:artothek:works-loan';c.execute('insert into model values(?,?,?)',(model,f,'de'))
c.execute('insert into entry values(?,?,?,?,?,?,?,?,?,?)',(member,model,'Duden:Artothek','Duden:Artothek:lending_of_paintings_or_sculpture','Artothek','Учреждение, выдающее картины или скульптуры во временное пользование.','Duden:Artothek; German Mixed R8 1/46159444',model,'-thek',json.dumps(['Artothek'])))
c.execute('insert into r35_family_national_status values(?,?,?,?,?,?)',(f,'de',None,member,'no_qualifying_standalone_primary_in_lexical_inventory; documented_derivative','Duden Art: different ordinary senses (manner, kind, species); Duden Artothek documents exactly ars/artis + thēkē and the artwork-lending sense. Langenscheidt art (collective works) → Kunst/Kunstwerke; OdeNet targeted Kunst; Duden Ars search lists expressions, not a free German arts-collection reading. German Mixed Art/285.921988 and lower-case art/10.398739 aggregate ranks are not attributed to the arts sense. https://www.duden.de/rechtschreibung/Art ; https://www.duden.de/rechtschreibung/Artothek ; https://de.langenscheidt.com/englisch-deutsch/art'))
c.execute('insert into r35_family_national_status values(?,?,?,?,?,?)',(f,'ru',None,None,'not_counted_as_a_fifth_full_primary_or_additional_derivative; no_zero_assigned','Русское искусство/произведения искусства; Академос records earlier standalone арт (искусство) as well as compound art- readings. No approved-corpus lower bound for this specific collective meaning in арт here. No claim that Russian lacks the word. https://orfo.ruslang.ru/abc/part?end=5432&start=5132 ; https://gramota.ru/meta/iskusstvo'))
old=c.execute("select sql from sqlite_master where name='current_candidate_source_disposition'").fetchone()[0];c.execute(old.replace('current_candidate_source_disposition','r34_current_source_status',1));c.execute('drop view current_candidate_source_disposition')
c.execute("""create view current_candidate_source_disposition as select p.target_synset,p.donor_language,p.donor_form,p.source_ids,p.r20,p.disposition,p.current_disposition,p.stage1_disposition,case when (p.target_synset,p.donor_language,p.donor_form)=('02743547-n','la','artem') then 'R35_native_potential_hybrid_collective_artworks' else p.latest_disposition end latest_disposition from r34_current_source_status p""")
assert c.execute("select count(*) from current_candidate_source_disposition where latest_disposition='individual_source_sense_review_outstanding'").fetchone()==(129,)
assert c.execute("select count(*) from current_boundary_eligible_family").fetchone()==(136,)
assert c.execute("select count(*) from membership_register where family=? and kind='primary' and active=1",(f,)).fetchone()==(4,)
assert c.execute("select count(*) from membership_register where family=? and kind='binding' and active=1",(f,)).fetchone()==(1,)
for key in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+key+' except select * from main.'+key).fetchall()
print([c.execute('select count(*) from '+key).fetchone()[0] for key in ('current_boundary_eligible_family','current_boundary_model','current_boundary_entry')],c.execute("select count(*) from history h join current_boundary_eligible_family f on f.id=h.family where h.role='primary'").fetchone())
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
c.commit();c.close();print('SHA256',hashlib.file_digest(open(dst,'rb'),'sha256').hexdigest())
