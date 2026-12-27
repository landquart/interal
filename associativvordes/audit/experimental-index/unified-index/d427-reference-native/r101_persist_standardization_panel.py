import sqlite3,pathlib,shutil,json,sys,hashlib
sha=lambda f:hashlib.file_digest(open(f,'rb'),'sha256').hexdigest()
src,dst,ref=sys.argv[1:];assert sha(src)=='01faa1af40e67a80c16b0664dbbd9c8c9875fced6ee838746bd555db55d0015b' and not pathlib.Path(dst).exists();p=json.load(open('r101-pil-pel-panel.json'));shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,));row=c.execute("select id from current_boundary_eligible_family where form='pil'").fetchall();assert len(row)==1;f=row[0][0]
c.executescript("""create table selection_standardization_panel(id text primary key,family text references family,disputed_position text,candidate_sounds text,pinned_scale_blob text,role text,calculated_leader text,computed_scores text,final_form_update int check(final_form_update in (0,1))) without rowid;
 create table selection_standardization_lemma(panel text references selection_standardization_panel,lang text,lemma text,pronunciations text,ipm_receipts text,source text,primary key(panel,lang,lemma)) without rowid;""")
c.execute('insert into selection_standardization_panel values(?,?,?,?,?,?,?,?,0)',('r101:pil_vowel',f,'p_V_l','["i","e"]','85fdbbb6c8a9a4b04444084a440f24740bc59da3',p['panel_scope'],p['result']['winner'],json.dumps(p['result'],sort_keys=True)))
for r in p['lemmas']:c.execute('insert into selection_standardization_lemma values(?,?,?,?,?,?)',('r101:pil_vowel',r['l'],r['lemma'],json.dumps(r['pronunciations'],ensure_ascii=False),json.dumps(r['IPM'],sort_keys=True),r['source']))
assert c.execute("select form from family where id=?",(f,)).fetchone()==('pil',) and c.execute('select count(*) from unified_index_family_catalog').fetchone()==(176,)
for tb in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+tb+' except select * from main.'+tb).fetchall()
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
c.commit();c.close();print('sha',sha(dst))
