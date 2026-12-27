"""python r54_native_pulmon.py recovered-r53.sqlite d423-reference.sqlite r54-lung-evidence.json recovered-r54.sqlite"""
import sqlite3,pathlib,shutil,hashlib,sys,json,math
src,ref,proof,dst=sys.argv[1:];assert not pathlib.Path(dst).exists()
sha=lambda f:hashlib.file_digest(open(f,'rb'),'sha256').hexdigest()
assert sha(src)=='468c966e6988e4f15f7318eb0e3d99172c5a8c9856c2e2a4bc8ade501301b2a9';e=json.load(open(proof));assert e['r19_r22_leads']==[0,0] and e['fr_verified_count']==1425
t=e['target'];assert t=='05387544-n';f='candidate:la:pulmo:PWN30:'+t;g='лёгкое как орган дыхания позвоночного; не переносные «лёгкие города», аппарат или название заболевания'
shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,))
assert not c.execute("select 1 from family where form in ('pulmon','polmon','pulmo','poumon')").fetchone()
c.execute('insert into exact_target_semantic_source values(?,?,?)',(t,e['wordnet_line'],json.dumps(['lung'])))
c.execute('insert into candidate_method_preflight values(?,?,?,?)',(f,'Checked all methodology and D423; a concrete respiratory organ has only a noun as applicable primary POS. The everyday controls lung, Lunge, poumon, pulmón, polmone, лёгкое do not give five matching complete words for this proposed base. German Lunge is inherited via the separate light-weight family, not a local derivative of pulmo; the Latin medical name is not an everyday pan-control name. Greek pneum- compounds need separate evidence and are not by default national pulmon members.','Not in R19 or R22. A reverse WordNet pertainym from pulmonary points directly to lung; verify the stem separately before national primary tests.','proceed'))
c.execute('insert into root_boundary_gate values(?,?,?,?,?,?)',(f,'pulmon',g,'https://www.oxfordlearnersdictionaries.com/definition/english/pulmonary; https://www.dictionnaire-academie.fr/article/A9P5044; https://dle.rae.es/pulmón; https://www.treccani.it/vocabolario/polmonare/','pass','Latin nominative pulmō versus genitive pulmōnis: the nasal is part of the stem, not the Interal agent or action suffix. English pulm-on- can be seen in learned family; national polmon-/pulmon- and French poumon vs learned pulmonaire retain recognizable correspondences. No decision between o/u or other sound positions in a normative form.'))
c.execute('insert into family values(?,?,?,?)',(f,'pulmon',g,'R54 potential ordinary candidate from reverse pertainym; no new family per spelling and no associative rating.'))
c.executescript("""create table r54_lung_country(family text references family,lang text,direct_noun text,decision text,source text,primary key(family,lang)) without rowid;
create table r54_lung_scope(lang text primary key,word text,certificate text,primary_member text) without rowid;
create table r54_source_countercheck(source text primary key,certificate text) without rowid;""")
de=e['de_original'];assert de['types']==1157685 and de['tokens']==156169536 and de['minimum']==1 and [de['forms'][w] for w in ('pulmo','pulmos','pulmones')]==[0,0,0]
assert c.execute("select positive_sources,highest_lemma_ipm from r47_lemma_coverage where (lang,lemma)=('de','pulmo')").fetchone()==(0,None)
assert c.execute("select highest_lemma_ipm from r47_lemma_coverage where (lang,lemma)=('en','pulmo')").fetchone()==(0.003740,)
assert e['ru_wordnet']['109361-N-141352']==['ЛЕГКОЕ','ЛЕГКИЕ'] and e['ru_wordnet']['8763-N-116426']==['ПУЛЬМОНОЛОГИЯ','ПУЛЬМОНОЛОГИЯ']
c.execute('insert into r54_source_countercheck values(?,?)',('German original complete 2018 wordforms, not the truncated published lemma list',json.dumps(de,sort_keys=True)))
c.execute('insert into r54_source_countercheck values(?,?)',('WordNet reverse pertainym',json.dumps([e['reverse_adj'],e['reverse_adj_line'],t,e['wordnet_line']])))
for l,w,st,note,url in [
('en','lung; learned Latin pulmo','not_full_proved','Even allowing every bare pulmo occurrence, highest available lemma frequency is 0.003740; pulmon/pulmones are likewise below 3. Do not rank lung as a primary member of the pulmon family.','https://dictionary.cambridge.org/dictionary/english/lung; https://www.oxfordlearnersdictionaries.com/definition/english/pulmonary'),
('de','Lunge; medical Pulmo','not_full_proved','Duden documents a real bare medical N, genitive Pulmo(s), plural Pulmones. None of the five approved German rank lists has a positive Pulmo; unlike that missing lemma result, the raw source actually has 0 tokens across the complete documented paradigm in its 156,169,536 word tokens. This is a true measured zero IN THIS ORIGINAL SOURCE ONLY, not in every German text. No 3 IPM support.','https://www.duden.de/rechtschreibung/Pulmo; https://www.duden.de/rechtschreibung/Lunge; upstream raw wordform audit'),
('fr','poumon','full_primary_skip','Ordinary anatomical N passes the scope floor; exclude Paris/forest as economic or green lungs. No French derivative developed for an associative chain.','https://www.dictionnaire-academie.fr/article/A9P3759; https://www.dictionnaire-academie.fr/article/A9P5044'),
('it','polmone','full_primary_skip','Ordinary anatomical N passes the scoped floor, excluding the green lung metaphor and artificial devices. No Italian derivative developed for an associative chain.','https://www.treccani.it/enciclopedia/polmone_%28Dizionario-delle-Scienze-Fisiche%29/'),
('es','pulmón','verify_primary_first','RAE explicitly documents the exact vertebrate-organ noun but also the sport/player and green-zone readings. The high total lemma frequency cannot itself mark the primary. Do not search or add Spanish derivatives before the scoped calculation.','https://dle.rae.es/pulmón'),
('ru','лёгкое','not_full_proved','Native noun лёгкое has a different base; мед. пульмо-/пульмон- is a combining element. University anatomical terminology explicitly identifies pulmo,-onis as the LATIN term opposite the Russian noun. No bare Russian пульмо, пульмон or пульмоны has a qualifying positive in any of four approved lists. Do not call missing rank entries zero across corpora.','RuWordNet:109361-N-141352; https://elib.usma.ru/bitstream/usma/17581/1/UMK_2022_024.pdf#page=117')]:
 c.execute('insert into national_derivative_gate values(?,?,?,?)',(f,l,st,note));c.execute('insert into r54_lung_country values(?,?,?,?,?)',(f,l,w,note,url))
for q in e['primary_scope']:
 l,w,N,M,n=q['lang'],q['word'],q['N'],q['M'],q['n'];ys=q['positive_indices'];k=len(set(ys));assert k==len(ys);v=k/n;z=1.96;low=(M*(v+z*z/(2*n)-z*math.sqrt(v*(1-v)/n+z*z/(4*n*n)))/(1+z*z/n))*1e6/N;assert abs(low-q['min_scope_ipm'])<1e-10 and low>=3
 mid='r54:primary:'+l+':'+w+':lung';c.execute('insert into candidate_frequency_work_order values(?,?,?)',(f,l,w))
 c.execute("insert into history(id,family,language,lexeme,word,pos,sense,gloss,role,disposition) values(?,?,?,?,?,'noun',?,?,'primary','verified_primary_scope')",(mid,f,l,'R54:'+l+':'+w,w,'PWN30:'+t,g))
 c.execute('insert into primary_operand_scope values(?,?,?,?,?)',(mid,f,l,t,'n'));c.execute('insert into recovery_primary_receipt values(?,?,?,?,?,?,?,?)',(mid,f,l,w,t,{'fr':'FMC_1425_verified_blocks_independent_POS_and_sense','it':'INC_pinned_completed_raw'}[l],low,q['addresses_sha']))
 c.execute('insert into r54_lung_scope values(?,?,?,?)',(l,w,json.dumps(q,sort_keys=True,ensure_ascii=False),mid))
for l,w,part,gl,url in [('en','pulmonary','-ary','лёгочный; относящийся к лёгким','https://www.oxfordlearnersdictionaries.com/definition/english/pulmonary; PWN30:02935115-a'),('de','pulmonal','-al','лёгочный','https://www.duden.de/rechtschreibung/pulmonal'),('ru','пульмонология','-логия','раздел медицины о болезнях органов дыхания','RuWordNet:8763-N-116426; https://gramota.ru/poisk?query=пульмонология&mode=slovari')]:
 assert c.execute('select highest_lemma_ipm from r47_lemma_coverage where (lang,lemma)=(?,?)',(l,w)).fetchone()[0]>0
 c.execute('insert into candidate_frequency_work_order values(?,?,?)',(f,l,w));md='r54:model:'+l+':pulmon:'+part;mid='r54:entry:'+l+':'+w;c.execute('insert into model values(?,?,?)',(md,f,l))
 c.execute('insert into entry values(?,?,?,?,?,?,?,?,?,?)',(mid,md,'R54:'+l+':'+w,'R54:'+l+':'+w+':dictionary-reading',w,gl,url,md,part,json.dumps(['pulmon-',w],ensure_ascii=False)))
assert c.execute("select count(*) from membership_register where family=? and kind='binding' and active=1",(f,)).fetchone()==(3,)
assert c.execute("select count(*) from membership_register where family=? and kind='primary'",(f,)).fetchone()==(2,)
assert c.execute("select count(*) from current_candidate_source_disposition where latest_disposition='individual_source_sense_review_outstanding'").fetchone()==(52,)
for tab,n in [('current_boundary_eligible_family',141),('current_boundary_model',4081),('current_boundary_entry',8282),('confirmed_national_associative_entry',8230)]:assert c.execute('select count(*) from '+tab).fetchone()==(n,)
for tab in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+tab+' except select * from main.'+tab).fetchall()
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
c.commit();c.close();print('SHA256',sha(dst))
