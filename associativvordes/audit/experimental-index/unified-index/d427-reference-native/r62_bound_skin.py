"""python r62_bound_skin.py recovered-r61.sqlite d423-reference.sqlite r62-frequency-proof.json.gz recovered-r62.sqlite"""
import sqlite3,pathlib,shutil,hashlib,sys,json,gzip
src,ref,fn,dst=sys.argv[1:];assert not pathlib.Path(dst).exists()
sha=lambda f:hashlib.file_digest(open(f,'rb'),'sha256').hexdigest()
assert sha(src)=='4daa864e621fa3f1d6de8ada0ad7525e6506c0dae2a664ed33afe2257a6e09bd'
shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,))
p=json.loads(gzip.decompress(pathlib.Path(fn).read_bytes()));assert len(p['files'])==30
c.executescript("""create table r62_bound_skin_words(lang text,path text,lemma text,rank int,actual_form text,ipm real,primary key(lang,path,lemma,rank,actual_form),foreign key(lang,path) references r47_frequency_inventory(lang,path)) without rowid;
create table r62_skin_country(family text references family,lang text,national_word text,bare_witnesses text,evidence text,primary key(family,lang)) without rowid;""")
for row in p['files']:
 l=row['language'];q=row['file'];assert c.execute("select 1 from r47_frequency_inventory where lang=? and path=? and git_blob=?",(l,q,row['git_blob'])).fetchone()
 for w,vals in row['hits'].items():
  for rank,form,ipm in vals:c.execute('insert into r62_bound_skin_words values(?,?,?,?,?,?)',(l,q,w,int(rank),form,float(ipm)))
t='05238282-n';f='candidate:grc:derma:PWN30:'+t;g='кожа как целый защитный и чувствительный орган, не слой дермы, шкура после снятия или придатки кожи'
assert not c.execute("select 1 from family where form in ('derm','derma','dermat')").fetchone()
assert not c.execute("select 1 from r22_derivative_first where target_synset=? union all select 1 from current_candidate_source_disposition where target_synset=?",(t,t)).fetchone()
c.execute('insert into exact_target_semantic_source values(?,?,?)',(t,p['hashes']['05238282'],json.dumps(['skin','tegument','cutis'])))
c.execute('insert into candidate_method_preflight values(?,?,?,?)',(f,'Common bodily concept, not a medical disease. Check skin / Haut / peau / piel / pelle or cute / кожа first. The superficially international dermis refers to a layer: French Académie A9D1669, Italian Treccani derma, Spanish RAE dermis. English PWN includes tegument, but no automatic internationalism: French Académie A9T0503 and German Duden Integument explicitly include appendages, plus RAE tegumento is a covering, not necessarily skin as an organ. Do not equate epidermis, cuticle, leather or integumentary system to the precise operand. No established Interal example of skin in the provided complete methodology or reference family.','Reverse PWN3 pertainym from adjective 02875707-a dermal (word 3) to 05238282-n cutis (word 3). Other readings of dermal refer to dermis/cuticle. National chains individually checked, not inferred from the English pointer.','proceed'))
c.execute('insert into root_boundary_gate values(?,?,?,?,?,?)',(f,'derm',g,'https://www.treccani.it/vocabolario/derma/ ; https://dle.rae.es/dermis ; Interal grammar §15 note 1.','pass','Greek dérma, genitive dérmatos. §15 explicitly exposes t in derivation of Greek nouns ending in ma, as in drama/dramatic; do not make a separate irreducible normative root dermat solely from its oblique or derivational stem. derm is a working identifier shared by modern derm-/dermat- groups, not winner of sound standardization. The Greek historical formation is not automatically a productive Interal -ma lexical suffix.'))
c.execute('insert into family values(?,?,?,?)',(f,'derm',g,'R62 potential ordinary research family; modern derm-/dermat- forms, §15; no sound standardization, A or Pe computed.'))
rows=[('en','skin','derm derma dermis','not_full_proved','PWN3 05238282-n vs 05239039-n and 02875707-a. Any candidate bare English words in the measured lists are below 3 even with all meanings included; common skin is not a derm- primary.'),
('fr','peau','derme derma','not_full_proved','Académie distinguishes whole organ https://www.dictionnaire-academie.fr/article/A9P1110 and deeper tissue https://www.dictionnaire-academie.fr/article/A9D1669 .'),
('es','piel','dermis derma dermo','not_full_proved','https://dle.rae.es/dermis identifies only a layer and also gives Greek whole-skin source, not a contemporary Spanish primary. All attested bare words individually below frequency threshold even pooling their readings.'),
('it','pelle; cute','derma','not_full_proved','https://www.treccani.it/vocabolario/cute/ names the whole organ; https://www.treccani.it/vocabolario/derma/ distinguishes its deeper layer and the Greek genitive.'),
('de','Haut','derm derma dermis','verify_primary_first','Dermis is generally a skin layer; other German medical and synonym readings should be checked. No German derivative added.'),
('ru','кожа','дерм дерма дермат','verify_primary_first','Do not count дерма as a whole-organ primary, or derive Russian membership from international-looking дерматит, without checking exact national primary alternatives first.')]
for l,w,bs,st,detail in rows:
 vals={x:c.execute('select max(ipm) from r62_bound_skin_words where lang=? and lemma=?',(l,x)).fetchone()[0] for x in bs.split()};assert all(0<u<3 for u in vals.values())
 c.execute('insert into national_derivative_gate values(?,?,?,?)',(f,l,st,detail));c.execute('insert into r62_skin_country values(?,?,?,?,?)',(f,l,w,json.dumps(vals,ensure_ascii=False,sort_keys=True),detail))
for l,w,part,source in [('en','dermatitis','-itis','PWN3:14224757-n, separate noun inflammation of skin.'),('fr','dermatite','-ite','https://www.cnrtl.fr/definition/dermatite ; cf. Académie française dermite https://www.dictionnaire-academie.fr/article/A9D1672 .'),('es','dermatitis','-itis','https://dle.rae.es/dermatitis'),('it','dermatite','-ite','https://www.treccani.it/vocabolario/dermatite/')]:
 assert c.execute("select max(ipm) from r62_bound_skin_words where lang=? and lemma=?",(l,w)).fetchone()[0]>0
 md='r62:model:'+l+':dermat:'+part;e='r62:entry:'+l+':'+w;c.execute('insert into candidate_frequency_work_order values(?,?,?)',(f,l,w));c.execute('insert into model values(?,?,?)',(md,f,l));c.execute('insert into entry values(?,?,?,?,?,?,?,?,?,?)',(e,md,'R62:'+l+':'+w,'PWN30:14224757-n',w,'воспаление кожи',source,md,part,json.dumps(['derm-/dermat-',w],ensure_ascii=False)))
assert c.execute("select count(*) from membership_register where family=? and kind='binding' and active=1",(f,)).fetchone()==(4,)
for tab,n in [('current_boundary_eligible_family',142),('current_boundary_model',4087),('current_boundary_entry',8288)]:assert c.execute('select count(*) from '+tab).fetchone()==(n,)
for tab in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+tab+' except select * from main.'+tab).fetchall()
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
c.commit();c.close();print('SHA256',sha(dst))
