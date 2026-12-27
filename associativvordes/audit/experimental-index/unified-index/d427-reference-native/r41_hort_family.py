"""python r41_hort_family.py recovered-r40.sqlite d423-reference.sqlite r41-hort-evidence.json recovered-r41.sqlite"""
import sqlite3,pathlib,shutil,hashlib,sys,json
src,ref,p,dst=sys.argv[1:];assert not pathlib.Path(dst).exists()
assert hashlib.file_digest(open(src,'rb'),'sha256').hexdigest()=='594103d05b69980622c7c73c54cf89601ab3f2e1a7deb9fc76db392015342e88'
r=json.load(open(p));q=r['verified_positive_catalog_addresses'];t='00765649-v';f='candidate:la:hortor:PWN30:'+t;scope='побуждать кого-либо к определённому действию; побуждение, увещевание'
shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,))
assert not c.execute("select 1 from family where form in ('hort','ort','exhort')").fetchone()
c.execute('insert into candidate_method_preflight values(?,?,?,?)',(f,'Checked complete methodology and pp23–29, 80/83; no already established normative hort for this sense. Modern encourage/urge, ermahnen, inciter, instar, esortare, побуждать do not offer five near-identical whole forms; do not treat genuine ex- derivatives as bare primary terms.','No active D423 family hort. German Hort and Latin hortus (garden) must not be used by spelling; a different meaning of hort is not evidence.','proceed'))
c.execute('insert into root_boundary_gate values(?,?,?,?,?,?)',(f,'hort',scope,'Lewis & Short: https://atlas.perseus.tufts.edu/dictionaries/entry/urn%3Acite2%3Ascaife-viewer%3Adictionary-entries.atlas_v1%3Alat.ls.perseus-eng2-n20992/ ; regional Oxford/Hachette/RAE/Treccani sources.','pass','hortor, hortari is a deponent verb, so its -or is grammatical, not the Interal agent suffix. The older horior/horitor are documented historical forms. No demonstrable Interal lexical suffix within the chosen modern hort- span; do not create an independent hor- by ancient etymology. Exhortari, in contrast, demonstrably has the prefix ex- outside this candidate span.'))
for k,rw in sorted(q.items()):
 l,w=k.split(':');bl=c.execute('select first_id,n,git_blob from d426_public_search_block where language=? and path=?',(l,rw['path'])).fetchone();assert bl and bl[0]<=rw['ordinal']<bl[0]+bl[1] and bl[2]==rw['git_blob']
 c.execute('insert into candidate_frequency_work_order values(?,?,?)',(f,l,w))
assert max(v for _,v in q['en:hort']['positive_ipm'])==0.413675 and max(v for _,v in q['fr:hort']['positive_ipm'])==0.006896 and max(v for _,v in q['es:horto']['positive_ipm'])==0.016837
c.execute('insert into family values(?,?,?,?)',(f,'hort',scope,'R41 potential ordinary p24; working stem only, orthographic h not normatively selected.'))
c.executescript("""
create table r41_hort_country(family text references family,language text,national_direct_forms text,primary_status text,derivative_entry text references entry,source text,primary key(family,language)) without rowid;
""")
data=[
('en','eng','urge, incite, urging, incitement','exhort','exhortation','-ation','No full unsuffixed national N/V with hort-; even all readings of hort are below both 3 and 0.5. Exhort has historical ex-; hortation and hortatory are derivatives.','https://www.oxfordlearnersdictionaries.com/definition/english/exhort; https://dictionary.cambridge.org/dictionary/english/hortatory'),
('fr','fra','inciter, pousser, incitation, encouragement','exhorter','exhortation','-ation','The modern word exhorter borrows prefixed exhortari, not an unsuffixed current primary word. Bare hort record 0.006896 cannot supply either threshold; no zero imputed to horter.','https://www.cnrtl.fr/etymologie/exhorter; https://www.cnrtl.fr/definition/exhortation'),
('es','esp','incitar, instar, inducir; incitación','exhortar','exhortación','-ación','RAE defines exhortar as verbally inciting someone to act; it borrows prefixed exhortari. Exhortación is explicitly the action noun of exhortar. Horto at most 0.016837 and no lexical proof of a qualifying unsuffixed urging word; hortar missing from lists is not zero.','https://dle.rae.es/exhortar; https://dle.rae.es/exhortación'),
('it','ita','incitare, spronare, esortare; incitamento','esortare','esortazione','-azione','Treccani explicitly traces esortare to ex- + hortari. Its common unprefixed semantic alternatives have different bases; orto for garden is not an urging noun. Esortazione is an action noun, not a primary N even when its total IPM exceeds 3 in a list.','https://www.treccani.it/vocabolario/esortare/; https://www.treccani.it/vocabolario/esortazione/')]
for l,lf,ords,v,w,comp,no,url in data:
 addr=q[l+':'+w];assert addr['positive_ipm'] and all(val>0 for _,val in addr['positive_ipm'])
 g=r['glemm_pair_receipts'][lf];assert any({a[0],a[1]}=={v,w} for a in g)
 mod='r41:model:'+l+':hort:'+comp;mid='r41:entry:'+l+':'+w
 c.execute('insert into model values(?,?,?)',(mod,f,l))
 c.execute('insert into entry values(?,?,?,?,?,?,?,?,?,?)',(mid,mod,'R41:'+l+':'+w,'R41:'+l+':'+w+':act_of_urging',w,'словесное побуждение к действию, увещевание',url,mod,comp,json.dumps([v,w],ensure_ascii=False)))
 c.execute('insert into r41_hort_country values(?,?,?,?,?,?)',(f,l,ords,'not_full_primary_with_confirmed_derivative',mid,no+' '+url+'; '+addr['git_blob']))
for l,ords,why in [('de','drängen, antreiben, ermahnen; Aufforderung, Ermahnung','Duden documents a distinct grammatical term Adhortativ referring to joint action. Ordinary German Hort has other meanings; no German primary or independent derivative model is added in this release. https://www.duden.de/rechtschreibung/Adhortativ'),
('ru','побуждать, настоятельно призывать; побуждение, увещание','Russian generic national words have a different root. Grammatical terms for joint exhortation are a separate search, not assigned a fictitious frequency or counted as a fifth chain.')]:
 c.execute('insert into r41_hort_country values(?,?,?,?,?,?)',(f,l,ords,'not_counted_as_an_additional_confirmed_chain',None,why))
old=c.execute("select sql from sqlite_master where name='current_candidate_source_disposition'").fetchone()[0];c.execute(old.replace('current_candidate_source_disposition','r40_current_source_status',1));c.execute('drop view current_candidate_source_disposition')
c.execute("""create view current_candidate_source_disposition as select p.target_synset,p.donor_language,p.donor_form,p.source_ids,p.r20,p.disposition,p.current_disposition,p.stage1_disposition,case when p.target_synset='00765649-v' and p.donor_language='la' and p.donor_form in ('hortor','exhortor','horior') then 'R41_one_ordinary_hort_family_not_three_source_roots' else p.latest_disposition end latest_disposition from r40_current_source_status p""")
assert c.execute("select count(*) from current_candidate_source_disposition where latest_disposition='individual_source_sense_review_outstanding'").fetchone()==(87,)
assert c.execute('select count(*) from outstanding_shared_lookup_jobs').fetchone()==(83,)
assert c.execute('select count(*) from current_boundary_eligible_family').fetchone()==(139,)
assert c.execute("select count(*) from membership_register where family=? and kind='binding' and active=1",(f,)).fetchone()==(4,)
assert c.execute("select count(*) from membership_register where family=? and kind='primary'",(f,)).fetchone()==(0,)
for key in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+key+' except select * from main.'+key).fetchall()
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
c.commit();c.close();print('SHA256',hashlib.file_digest(open(dst,'rb'),'sha256').hexdigest())
