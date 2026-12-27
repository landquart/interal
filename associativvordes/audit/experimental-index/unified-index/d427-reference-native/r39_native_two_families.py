"""python r39_native_two_families.py recovered-r38.sqlite d423-reference.sqlite r39-two-family-evidence.json recovered-r39.sqlite"""
import sqlite3,pathlib,shutil,hashlib,sys,json,math
src,ref,p,dst=sys.argv[1:];assert not pathlib.Path(dst).exists()
assert hashlib.file_digest(open(src,'rb'),'sha256').hexdigest()=='6ef82f5f64a93caf614c5e4852b4b15d15cd964fc740d0dbde39fa0d83855b2a'
r=json.load(open(p));shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,))
vt,st='00183505-n','02242464-v';vf='candidate:la:votum:PWN30:'+vt;sf='candidate:la:vendere:PWN30:'+st;sg='обмен товара или другого предмета продажи на деньги либо их эквивалент: продавать / продажа';vg=c.execute('select sense from root_boundary_gate where family_id=?',(vf,)).fetchone()[0]
assert not c.execute("select 1 from family where form in ('vend','vot')").fetchone()
c.execute('insert into candidate_method_preflight values(?,?,?,?)',(sf,'No independently specified vend- in the complete methodology or exemplar. Ordinary six national equivalents of §39 do not supply five near-identical full words. IDS sell gives three Romance descendants but DE/EN/RU have other ordinary bases; WOLD English sell is not classified as a loan.','115-family reference checked: ven means coming and is not the selling base; da is an independent family, not a productive lexical suffix in modern vend-.','proceed'))
c.execute('insert into root_boundary_gate values(?,?,?,?,?,?)',(sf,'vend',sg,'https://www.dictionnaire-academie.fr/article/A9V0354; https://ufal.mff.cuni.cz/universal-derivations; IDS 11-820.','pass','The historical fusion venum dare is documented; no independent lexical Interal affix is demonstrated inside modern vend-. Latin infinitive -ere is outside the proposed span. Do not equate vend- with the independent ven- meaning come. No normative spelling choice.'))
labels={vt:(vf,'vot',vg,'potential_hybrid'),st:(sf,'vend',sg,'potential_ordinary')}
def fixed(row):
 n,k,M,N,loss=[row[w] for w in ('n','k','M','N','maximum_lost')];p=k/n;z=1.96;low=(M*(p+z*z/(2*n)-z*math.sqrt(p*(1-p)/n+z*z/(4*n*n)))/(1+z*z/n)-loss)*1e6/N
 assert n==64 and k==len(set(row['positive_indices'])) and abs(low-row['lower_ipm'])<1e-10 and low>=row['threshold']=={'V':0.5,'N':3}[row['pos']]
for row in r['rows']:
 fixed(row);c.execute('insert or ignore into candidate_frequency_work_order values(?,?,?)',(labels[row['target']][0],row['language'],row['word']))
assert len(r['rows'])==14
for t,(f,l,s,typ) in labels.items():c.execute('insert into family values(?,?,?,?)',(f,l,s,'R39 '+typ+' per p24, handle only, not a final normative selection'))
c.executescript("""
create table r39_family_profile(family text primary key references family,target text references exact_target_semantic_source,profile text,applies text not null,stage text not null) without rowid;
create table r39_pos_scope(family text references r39_family_profile,lang text,lemma text,pos text,role text,lower_ipm real,primary_member text,proof text not null,primary key(family,lang,lemma,pos)) without rowid;
create table r39_country_status(family text references r39_family_profile,lang text,status text,evidence text not null,primary key(family,lang)) without rowid;
create table r39_ethnic_derivative(entry_id text primary key references entry,family text references family,lang text,model_id text references model,source text not null) without rowid;
""")
for t,(f,l,s,typ) in labels.items():
 c.execute('insert into r39_family_profile values(?,?,?,?,?)',(f,t,typ,'noun and verb both required; different lemma/POS floors never added','Classification of a candidate only; national records and current spelling are not a normative decision.'))
for row in r['rows']:
 t,l,w,pos=row['target'],row['language'],row['word'],row['pos'];f=labels[t][0];role='verified_primary' if t==vt or pos=='V' else ('verified_suffixed_derived_action_noun' if l=='it' else 'sense_frequency_proven_national_morpheme_class_not_counted_yet')
 ident=f'r39:primary:{t}:{l}:{w}:{pos}' if role=='verified_primary' else None
 if ident:
  gloss=vg if t==vt else sg;part={'N':'noun','V':'verb'}[pos]
  # Scope target is shared by the cross-POS profile, but verbal lexemes are not stored as if they were English noun synsets.
  lexsense=('PWN30:02461314-v' if t==vt and l=='en' and pos=='V' else ('PWN30:'+vt if t==vt and l=='en' else 'R39:'+l+':'+w+':'+part+':'+('voting' if t==vt else 'selling')))
  c.execute("insert into history(id,family,language,lexeme,word,pos,sense,gloss,role,disposition) values(?,?,?,?,?,?,?,?,'primary','verified_primary_scope')",(ident,f,l,'R39:'+l+':'+w+':'+part,w,part,lexsense,gloss));c.execute('insert into primary_operand_scope values(?,?,?,?,?)',(ident,f,l,t,{'N':'n','V':'v'}[pos]));c.execute('insert into recovery_primary_receipt values(?,?,?,?,?,?,?,?)',(ident,f,l,w,t,{'en':'EMC','fr':'FMC_401_final_blocks','es':'Spanish_FineWeb2_part1_full_denominator','it':'INC'}[l],row['lower_ipm'],row['address_hash']))
 c.execute('insert into r39_pos_scope values(?,?,?,?,?,?,?,?)',(f,l,w,pos,role,row['lower_ipm'],ident,json.dumps(row,sort_keys=True,ensure_ascii=False)))
vr=r['vote_lexical_addresses'];sr=r['vend_lexical_addresses']
for e in [*vr.values(),*sr.values()]:
 bl=c.execute('select first_id,n,git_blob from d426_public_search_block where language=? and path=?',(e['language'],e['path'])).fetchone();assert bl and bl[0]<=e['ordinal']<bl[0]+bl[1] and bl[2]==e['git_blob']
assert max(float(v) for _,v in sr['en:vend']['positive_ipm'])==2.270703
def deriv(f,l,w,pos,component,gloss,ev):
 model=f'r39:model:{f}:{l}:{component}';member=f'r39:entry:{f}:{l}:{w}';c.execute('insert into model values(?,?,?)',(model,f,l))
 c.execute('insert into entry values(?,?,?,?,?,?,?,?,?,?)',(member,model,'R39:'+l+':'+w+':'+pos,'R39:'+l+':'+w+':checked-reading',w,gloss,ev,model,component,json.dumps([w],ensure_ascii=False)))
 c.execute('insert into r39_ethnic_derivative values(?,?,?,?,?)',(member,f,l,model,ev))
deriv(vf,'ru','вотирование','noun','-ни(е)','принятие решения через голосование; отглагольное существительное','GLeMM2, UDer DeriNetRU and DerivBaseRU parent/child in R38; https://kartaslov.ru/значение-слова/вотирование (МАС РАН); approved RuWaC 0.157016. Carrier -ирова- is not an independent extra lexical model.')
deriv(sf,'en','vendor','noun','-or','продавец: человек или фирма, продающие товар или услугу','https://www.merriam-webster.com/dictionary/vendor; MorphyNet eng row 220435; national positive search addresses in R39. The root POS annotation in MorphyNet is not used to invent a frequent free noun vend.')
deriv(sf,'de','Vending','noun','-ing','автоматизированная продажа; не продажа вообще','Bundesverband der Deutschen Vending-Automatenwirtschaft, https://www.bdv-vending.de/branche/; approved German lexical address for vending, 0.006437; English borrowed formation, no artificial German vend parent.')
deriv(sf,'ru','вендинг','noun','-инг','продажа товаров/услуг с помощью автоматов; не общий нейтральный эквивалент продажи','https://zpp.rospotrebnadzor.ru/news/federal/575850; https://ru.wiktionary.org/wiki/вендинг (word etymology); approved search observations 0.281264 and 0.066149. Do not substitute вендор meaning supplier or producer.')
deriv(sf,'it','vendita','noun','-ita','продажа, именное обозначение действия vendere с дополнительным суффиксом','Treccani expressly lists vendita under https://www.treccani.it/vocabolario/ita1/ ; https://www.treccani.it/vocabolario/vendita/ ; MorphyNet ita row 40797, vendere→vendita V/N ita suffix. Positive target frequency does not make it primary.')
for l in ('en','fr','es','it'):c.execute('insert into r39_country_status values(?,?,?,?)',(vf,l,'full_primary_N_and_V_do_not_count_associative_chain','Independent primary noun and verb proofs in r39_pos_scope.'))
c.execute('insert into r39_country_status values(?,?,?,?)',(vf,'ru','not_full_primary_with_confirmed_action_noun_derivative','Required verb вотировать does not reach 0.5 even at its total POS-independent maximum, 0.02205; standard alternative голосовать has a different base. Suffixed вотирование is attested and does not fill the primary N slot. Вотум is a real separate noun; its high total in one corpus (6.413316) is not evidence that every instance is the exact ballot scope.'))
c.execute('insert into r39_country_status values(?,?,?,?)',(vf,'de','candidate_readings_listed_no_fifth_full_claim','German Votum/votieren are independently attested in the voting context (Duden https://www.duden.de/rechtschreibung/Votum and https://www.duden.de/rechtschreibung/votieren); aggregate is not POS-and-sense proof for both. RU already suffices for the hybrid condition.'))
for l,why in [('en','Even if every observed vend occurrence were a sale noun, maximum 2.270703 IPM across five addresses is below 3. Vendue is a public auction and max 0.00187; vending and vendition are suffixed. The modern unrelated noun sale and verb sell were checked, including IDS and WOLD. Do not declare vend absent as a verb.'),
('de','IDS verkaufen; ordinary nouns Verkauf/Veräußerung; BDV explicitly defines Vending as machine-mediated sale only. No ordinary qualifying unsuffixed national sale noun and verb with vend-. Do not turn the absence of an entry into an IPM of zero.'),
('ru','IDS prodat, national продавать/продажа of another base are frequent. No general sale-equivalent noun from vend-: bare венд maximum 0.301744, below 3; вендинг is restricted to automatic sales and has an additional lexical formative.'),
('it','Positive vendere V. The direct noun vendita is explicitly suffixed, and is preserved as a derivative even at a strong IPM. Other usual general nominal alternatives (compravendita, cessione, smercio) do not supply an unsuffixed noun with this root. An infinitive in ordinary verbal use is not evidence of a separate established noun for this exact scope.')]:c.execute('insert into r39_country_status values(?,?,?,?)',(sf,l,'not_full_primary_with_confirmed_derivative',why))
for l,why in [('fr','vendre is an attested V. Vente has high frequency in the correct N meaning and is historically a substantivized Latin participle (Académie A9V0383); do not mechanically impose the Italian suffix analysis on present-day French.'),('es','vender is an attested V. Venta is frequent in the correct N meaning and comes from the Latin nominalized venditum/vendita (RAE); no automatic transfer of the Italian -ita analysis.')]:
 c.execute('insert into r39_country_status values(?,?,?,?)',(sf,l,'verified_primary_verb_separate_noun_scope_receipt_no_full_claim',why))
old=c.execute("select sql from sqlite_master where name='current_candidate_source_disposition'").fetchone()[0];c.execute(old.replace('current_candidate_source_disposition','r38_current_source_status',1));c.execute('drop view current_candidate_source_disposition')
c.execute("""create view current_candidate_source_disposition as select p.target_synset,p.donor_language,p.donor_form,p.source_ids,p.r20,p.disposition,p.current_disposition,p.stage1_disposition,case when p.target_synset='00183505-n' and p.donor_language='la' and p.donor_form in ('voveo','voveō') then 'R39_native_potential_hybrid_vot_aliases_one_family' when (p.target_synset,p.donor_language,p.donor_form)=('02242464-v','la','vēndere') then 'R39_native_potential_ordinary_vend' else p.latest_disposition end latest_disposition from r38_current_source_status p""")
assert c.execute("select count(*) from current_candidate_source_disposition where latest_disposition='individual_source_sense_review_outstanding'").fetchone()==(100,)
assert c.execute("select count(*) from outstanding_shared_lookup_jobs").fetchone()==(95,)
for f,np,nb in [(vf,8,1),(sf,3,4)]:
 assert c.execute("select count(*) from membership_register where family=? and kind='primary' and active=1",(f,)).fetchone()==(np,)
 assert c.execute("select count(*) from membership_register where family=? and kind='binding' and active=1",(f,)).fetchone()==(nb,)
for key in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+key+' except select * from main.'+key).fetchall()
assert c.execute('select count(*) from current_boundary_eligible_family').fetchone()==(138,)
print([c.execute('select count(*) from '+key).fetchone()[0] for key in ('current_boundary_eligible_family','current_boundary_model','current_boundary_entry')],c.execute("select count(*) from history h join current_boundary_eligible_family f on f.id=h.family where h.role='primary'").fetchone())
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
c.commit();c.close();print('SHA256',hashlib.file_digest(open(dst,'rb'),'sha256').hexdigest())
