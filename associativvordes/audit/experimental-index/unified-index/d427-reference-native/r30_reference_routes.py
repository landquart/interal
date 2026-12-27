"""python r30_reference_routes.py recovered-r29.sqlite d423-reference.sqlite recovered-r30.sqlite"""
import hashlib,sys,sqlite3,pathlib,shutil
src,ref,dst=sys.argv[1:];assert not pathlib.Path(dst).exists()
assert hashlib.file_digest(open(src,'rb'),'sha256').hexdigest()=='19aa554145c84778dfdb79ce2ad85f6e2847e84da08c18fb2ec979dd1c833d21'
shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,))
c.executescript("""
create table root_boundary_policy(rule_id text primary key,rule text not null,authority text not null) without rowid;
insert into root_boundary_policy values('current_interal_inventory_only','An internal formative blocks a whole candidate root on affix grounds only if the affix belongs to the Interal inventory and its segmentation here is demonstrated. A purely historical formative absent from that inventory is not a ground to split the candidate. Root spans remain subject to semantic checks, national equivalence and standardization.','Owner instruction: Так надо смотреть только по аффиксам интераля и всё. Circul корень.');
create table r30_existing_family_evidence(target text,canonical_family text not null references family,member text not null,scope text not null,source text not null,primary key(target,member)) without rowid;
create table r30_target_examples(target text,lang text,form text,role text,primary key(target,lang)) without rowid;
""")
assert c.execute("select span from root_boundary_gate where verdict='hold'").fetchall()==[('circul',)]
c.execute("""update root_boundary_gate set verdict='pass',source=source||'; owner decision; methodology §§80–83',analysis='Owner confirms: circul- is a root. Latin diminutive morphology is historical, not a blocking Interal suffix -ul-. Keep the circul family separately; do not merge it with circ. Confirming its boundary does not assert all member senses, frequencies, or final adapted spelling.' where span='circul'""")
defs={'02421374-v':('liber',[6004,6025,6038,6051],['liberate','befreien','libérer','liberar','liberare','освободить'],'Release from confinement. The actual original family includes this sense in FR and EN. No separate liberare root.','https://www.dictionnaire-academie.fr/; PWN30:02421374-v; protected family glosses'),
'02497062-v':('liber',[6004,6038,6051],['liberate','befreien','libérer','liberar','liberare','освободить'],'Grant freedom (e.g. to an enslaved person). The original EN entry includes causing a person to be free and the original Spanish and Italian also admit this broader reading. Distinguish from the restricted captivity sense.','PWN30:02497062-v; baseline member 6004, 6038, 6051'),
'08621598-n':('pon',[9132,9204],['position','Position','position','posición','posizione','положение'],'Spatial place occupied, not an opinion, a job or a stance. Latin positio is derived from ponere; national derivatives are already in the pon family.','https://dictionnaire-academie.fr/article/A9P3574; PWN30:08621598-n')}
for t,(family,ids,forms,scope,url) in defs.items():
 for m in ids:
  mid='et11:membership:'+str(m);fid='et11:family:'+family
  assert c.execute('select 1 from exemplar.history where family=? and id=?',(fid,mid)).fetchone()
  c.execute('insert into r30_existing_family_evidence values(?,?,?,?,?)',(t,fid,mid,scope,url))
 for l,w in zip(('en','de','fr','es','it','ru'),forms):c.execute('insert into r30_target_examples values(?,?,?,?)',(t,l,w,'national target gloss; not an automatic family member or IPM claim'))
v=c.execute("select sql from sqlite_master where name='current_candidate_source_disposition'").fetchone()[0]
c.execute(v.replace('current_candidate_source_disposition','r29_current_source_status',1));c.execute('drop view current_candidate_source_disposition')
c.execute("""create view current_candidate_source_disposition as select p.target_synset,p.donor_language,p.donor_form,p.source_ids,p.r20,p.disposition,p.current_disposition,p.stage1_disposition,case when p.latest_disposition='individual_source_sense_review_outstanding' and exists(select 1 from r30_existing_family_evidence w where w.target=p.target_synset) then 'R30_exact_word_member_already_in_reference_family_no_new_root' else p.latest_disposition end latest_disposition from r29_current_source_status p""")
assert c.execute("select count(*) from current_candidate_source_disposition where latest_disposition='individual_source_sense_review_outstanding'").fetchone()==(159,)
assert c.execute("select count(*) from current_boundary_eligible_family").fetchone()==(136,)
for t in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+t+' except select * from main.'+t).fetchall()
print([c.execute('select count(*) from '+t).fetchone()[0] for t in ('current_boundary_eligible_family','current_boundary_model','current_boundary_entry')],c.execute("select count(*) from history h join current_boundary_eligible_family f on f.id=h.family where role='primary'").fetchone())
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
c.commit();c.close();print('SHA256',hashlib.file_digest(open(dst,'rb'),'sha256').hexdigest())
