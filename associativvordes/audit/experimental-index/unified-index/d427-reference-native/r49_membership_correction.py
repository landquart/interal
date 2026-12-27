"""python r49_membership_correction.py recovered-r48.sqlite d423-reference.sqlite recovered-r49.sqlite
No correspondence in meaning between the derivative and bare root is required. Existing owner-approved reference remains untouched."""
import sqlite3,pathlib,shutil,hashlib,sys,json
src,ref,dst=sys.argv[1:];assert not pathlib.Path(dst).exists()
sha=lambda f:hashlib.file_digest(open(f,'rb'),'sha256').hexdigest()
assert sha(src)=='11e21b1e066d9f9d1d15043d3e944d5f032a45fe0777e6c9ac74ac963cea5676';shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,))
oldfam=dict(c.execute("select form,id from current_boundary_eligible_family f where not exists(select 1 from r28_reference_family z where z.id=f.id)"));assert len(oldfam)==25
c.executescript("""create table national_derivative_gate(family_id text not null,lang text not null check(lang in ('en','de','fr','es','it','ru')),state text not null check(state in ('full_primary_skip','not_full_proved','verify_primary_first','other_type_skip')),reason text not null,primary key(family_id,lang)) without rowid;
create table r49_derivative_reaudit(target text,donor_lang text,donor text,prior text,action text,reason text,primary key(target,donor_lang,donor)) without rowid;
create table r49_national_relationship_receipt(target text,lang text,source_record text,action text,note text,primary key(target,lang,source_record)) without rowid;""")
c.execute("insert into documented_lexical_route values(?,?,?,?,?)",(oldfam['atom'],'atom','type3','R21 established the noun atom for all six; p28 uses it to demonstrate that only the noun is applicable, not to designate a type-2 family.','Archive experimental example and all original evidence; no new derivative search in a type-3 case. Not part of 115 D423 families.'))
for root,f in oldfam.items():
 for l in ('en','de','fr','es','it','ru'):
  st='verify_primary_first';why='Earlier root/word records alone do not prove incomplete primary representation. Before any new derivative search, determine all applicable parts of speech and their individual primary results. Historical observations remain available, not automatically countable.'
  if root=='atom':st='other_type_skip';why='R21 complete internationalism route for this exact organ-independent concept, six controls; p28 primary example retained only.'
  elif root=='autumn':
   yes=c.execute('select primary_member,derivative_member from r25_family_national_status where family=? and language=?',(f,l)).fetchone()
   if yes[0]:st='full_primary_skip';why='N-only season; R25 verified primary.'
   elif yes[1]:st='not_full_proved';why='R25 documented national absence of qualifying primary counterpart with a recorded derivative.'
  elif root=='art':
   yes=c.execute('select primary_id,derivative_entry from r35_family_national_status where family=? and lang=?',(f,l)).fetchone()
   if yes[0]:st='full_primary_skip';why='R35 meaning works of art collectively; one applicable part of speech, N, passed.'
   elif yes[1]:st='not_full_proved';why='R35 German Kunst versus non-equivalent free Art; cognate derivative available.'
  elif root in ('vot','vend'):
   current=c.execute('select status,evidence from r39_country_status where family=? and lang=?',(f,l)).fetchone();why=current[1]
   if current[0].startswith('full_primary_'):st='full_primary_skip'
   elif current[0].startswith('not_full_primary'):st='not_full_proved'
  elif root=='hort' and l in ('en','fr','es','it'):st='not_full_proved';why='R41 documented non-full national representation and appropriate lexical paths.'
  elif root=='men' and l in ('en','fr','es','it'):st='not_full_proved';why='R46 documented non-full bare m-V-n; dictionary-/word-formation evidence retained. Do not restrict derivatives to issuing threats or count their meaning as a primary.'
  elif root in ('mar','noct') and l=='it':st='full_primary_skip';why='N-only sea/night concept; physical Italian primary membership mare/notte exists and is confirmed. No new Italian derivative search.'
  elif root in ('abol','invit','pun'):
   pr=c.execute("select group_concat(word) from history where family=? and language=? and role='primary'",(f,l)).fetchone()[0]
   if pr:why='Confirmed national verb '+pr+'. Noun and verb apply to this action: first resolve the independent noun (including possible conversion/related alternations); a verb alone cannot justify either automatic FULL or immediate derivative search. Existing derivative is not erased.'
  c.execute('insert into national_derivative_gate values(?,?,?,?)',(f,l,st,why))
assert c.execute('select count(*) from national_derivative_gate').fetchone()==(150,)
# Freeze additional lookup/admission for full, other-type and unverified countries. D423 is never rewritten by this migration.
c.executescript("""create trigger require_primary_check_before_new_national_model before insert on model when not exists(select 1 from r28_reference_family r where r.id=new.family) and not exists(select 1 from national_derivative_gate g where g.family_id=new.family and g.lang=new.language and g.state='not_full_proved') begin select raise(abort,'primary gate: no national derivative search before proven incomplete primary representation');end;
create trigger require_primary_check_before_new_derivative before insert on entry when exists(select 1 from model m where m.id=new.model and not exists(select 1 from r28_reference_family r where r.id=m.family) and not exists(select 1 from national_derivative_gate g where g.family_id=m.family and g.lang=m.language and g.state='not_full_proved')) begin select raise(abort,'full, other-type or unverified national chain: retain an external observation only, no derivative admission');end;
drop view current_boundary_model;
create view current_boundary_model as select m.* from model m join current_boundary_eligible_family f on f.id=m.family where not exists(select 1 from national_derivative_gate g where g.family_id=m.family and g.lang=m.language and g.state in ('full_primary_skip','other_type_skip'));
create view confirmed_national_associative_entry as select e.*,m.family,m.language from current_boundary_entry e join model m on e.model=m.id where exists(select 1 from r28_reference_family r where r.id=m.family) or exists(select 1 from national_derivative_gate g where g.family_id=m.family and g.lang=m.language and g.state='not_full_proved');
create view current_national_search_queue as select family_id,lang,state,reason from national_derivative_gate where state='not_full_proved';""")
actions={}
def action(t,l,w,flag,note):
 prior=c.execute("select latest_disposition from current_candidate_source_disposition where (target_synset,donor_language,donor_form)=(?,?,?)",(t,l,w)).fetchone();assert prior and (t,l,w) not in actions
 actions[t,l,w]=flag;c.execute('insert into r49_derivative_reaudit values(?,?,?,?,?,?)',(t,l,w,prior[0],flag,note))
for l in ('es','pt','roa-opt'):
 action('07601809-n',l,'caramelo','reopen_primary_and_form','The actual derivative meaning heating/browning sugar does NOT exclude its cognate relationship with the same caramel base. Distinguish exact candy reading only for testing primary N. Check type then primary first in each country; do not treat this correction as automatic family admission.')
for l,w in [('grc','κάλαμος'),('la','canamella'),('la-lat','calamellus')]:action('07601809-n',l,w,'retain_independent_boundary_reason','Competing historical analyses or lexical formative; not three separate candy roots. The original related-word path is retained for examining national stem preservation, never rejected merely because the historical object was a plant.')
for t,l,w in [('06304671-n','grc','λαμβάνω'),('06304671-n','grc','συλλαμβάνω'),('08248157-n','grc','ὀρχέομαι'),('08248157-n','grc','ὀρχοῦμαι')]:
 action(t,l,w,'retain_independent_boundary_reason','Different documented historical stem/complete word, not a second independent root for the derivative meaning. Keep original etymological pathways as possible root-level evidence, subject to undeformed national correspondence and the primary gate. Difference of meaning is not an exclusion rule.')
addback={'spatium','aquila','ops','pilus','syllaba','codex','caput','calamus'}
for t,l,w in c.execute("select target_synset,donor_language,donor_form from current_candidate_source_disposition where latest_disposition='previous_witness_reviewed'").fetchall():
 if w in addback:
  why={'spatium':'Spatial adjectives need not mean unbounded space.','ops':'Imitating behaviour vs making a physical copy is no disproof of derivational kinship; verify the disputed segmentation of (co)opia and the modern national reflex independently.','codex':'Coder and codifier may differ in meaning without leaving the same family.','calamus':'Remote/competing reed-to-candy history needs real morphological evidence. Do not reject just because of the change in meaning.'}.get(w,'Preliminary check of a source witness, not a final root/type or primary-coverage decision.')
  action(t,l,w,'reopen_primary_and_form',why+' Former R20 pilot marker is not a completed evaluation. No new national derivatives to be searched before primary coverage is known.')
 else:
  why={'vōtum':'Same source group already evaluated as the one vot family in R39.','moneō':'Existing mon family and documented -ment derivative in R36; monumental is not excluded merely because its meaning changed.','porus':'R47 anatomical pore has an independent complete type-3 word; porous referring to material remains a historically related formation without further type-2 search.','specio':'Earlier attested spec/spectrum relation R36 remains; spectral need not equal to look.','gubernō':'Root guvern- is attested in the methodology; governorship is not an additional meaning of the bare root.','professor':'Agent noun built on the documented profess- stem: the noun title is not a fresh unanalyzed -or root. Other professus/profiteor routes remain open.'}[w]
  action(t,l,w,'earlier_pilot_reconciled_without_new_type2',why)
for t,l,w in [('05868954-n','la','faciō'),('09428967-n','la','sedeō'),('06323612-n','la','verbum')]:
 action(t,l,w,'keep_higher_priority_word_not_semantic_rejection','The complete target independently passed type 3 (R24). Preserve the etymological evidence of a differently meaning derivative, no separate family/chain search.')
# Keep the already obtained derivational records for named examples, including exact source rows. No new ethnic dictionary search is performed where a type/primary gate already stops.
for t,l,source,note in [('07601809-n','en','MorphyNet 14316','caramel → caramelize'),('07601809-n','fr','MorphyNet 1687','caramel → caraméliser'),('07601809-n','es','MorphyNet 8640','caramelo → caramelizar'),('07601809-n','it','MorphyNet 41649','caramello → caramellare')]:
 c.execute('insert into r49_national_relationship_receipt values(?,?,?,?,?)',(t,l,source,'same_root_witness_reinstated_do_not_score',note+'; related regardless of the exact manufactured confection; not itself primary proof or an instruction to search before the primary gate.'))
for t in ('05868954-n','03104594-n','00028651-n','04076713-n','05245906-n','06667317-n','09428967-n','06323612-n','11420831-n'):
 for l,raw in c.execute('select language,derivative_rows from r20_language_review where target_synset=?',(t,)).fetchall():
  if raw in ('[]','{}','null'):continue
  c.execute('insert or ignore into r49_national_relationship_receipt values(?,?,?,?,?)',(t,l,'R20:'+hashlib.sha256(raw.encode()).hexdigest(),'original_morphological_evidence_not_adjudicated_by_target_gloss',raw))
v='current_candidate_source_disposition';before=c.execute("select sql from sqlite_master where name=?",(v,)).fetchone()[0];c.execute(before.replace(v,'r48_current_source_status',1));c.execute('drop view '+v)
c.execute("""create view current_candidate_source_disposition as select p.target_synset,p.donor_language,p.donor_form,p.source_ids,p.r20,p.disposition,p.current_disposition,p.stage1_disposition,case when a.action='reopen_primary_and_form' then 'individual_source_sense_review_outstanding' when a.action='earlier_pilot_reconciled_without_new_type2' then 'R49_reconciled_earlier_pilot_no_additional_family' else p.latest_disposition end latest_disposition from r48_current_source_status p left join r49_derivative_reaudit a on (a.target,a.donor_lang,a.donor)=(p.target_synset,p.donor_language,p.donor_form)""")
assert c.execute("select count(*) from current_candidate_source_disposition").fetchone()==(287,)
assert c.execute("select count(*) from current_candidate_source_disposition where latest_disposition='individual_source_sense_review_outstanding'").fetchone()==(64,)
assert not c.execute("select 1 from current_boundary_model where family=?",(oldfam['atom'],)).fetchall()
assert not c.execute("select 1 from current_boundary_model where family=? and language='it'",(oldfam['noct'],)).fetchall()
assert c.execute('select count(*) from r48_non_type2_derivative').fetchone()==(18,) # historical evidence only, zero added to a chain
for tab in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+tab+' except select * from main.'+tab).fetchall()
for tab in ('current_boundary_eligible_family','current_boundary_model','current_boundary_entry','confirmed_national_associative_entry','outstanding_shared_lookup_jobs'):print(tab,c.execute('select count(*) from '+tab).fetchone()[0])
print('primary',c.execute("select count(*) from history h join current_boundary_eligible_family f on h.family=f.id where h.role='primary'").fetchone()[0]);print(c.execute('select state,count(*) from national_derivative_gate group by state').fetchall())
try:c.execute("insert into model values('test:forbidden',?,'it')",(oldfam['noct'],));raise AssertionError('missing trigger')
except sqlite3.IntegrityError as e:assert 'primary gate' in str(e)
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
c.commit();c.close();print('SHA256',sha(dst))
