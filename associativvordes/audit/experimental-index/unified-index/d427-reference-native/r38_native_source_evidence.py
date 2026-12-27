"""python r38_native_source_evidence.py recovered-r37.sqlite d423-reference.sqlite r38-resource-evidence.json recovered-r38.sqlite"""
import sqlite3,pathlib,shutil,hashlib,sys,json
src,ref,p,dst=sys.argv[1:];assert not pathlib.Path(dst).exists()
assert hashlib.file_digest(open(src,'rb'),'sha256').hexdigest()=='38e0fe51cb86e144ce34a43bd3753dd512f84c87a4bbda0ef2771626934365ec'
r=json.load(open(p));shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,))
c.executescript("""
create table r38_source_inventory(source text primary key,scope text not null,proof text not null) without rowid;
create table r38_structural_pointer(source text,lang text,parent text,child text,direction text,receipt text,interpretation text not null,primary key(source,lang,parent,child)) without rowid;
create table r38_crosslingual_pointer(source text,id text,lang text,sense text,form text,cognate_set text,borrowing_code text,primary key(source,id)) without rowid;
create table r38_national_operand(known_target text references exact_target_semantic_source,lang text,lemma text,role text,ipm_receipt text not null,interpretation text not null,primary key(known_target,lang,lemma)) without rowid;
""")
by=r['glemm']['by_language'];assert sum(q['archive_rows']['pairs'] for q in by.values())==2111325 and sum(q['glemm_edges_not_in_checked_morphynet'] for q in by.values())==3572
c.execute('insert into r38_source_inventory values(?,?,?)',('GLeMM2','Actual scans of both pairs and defs for every one of six control languages; no automatic family acceptance.',json.dumps(r['glemm'],ensure_ascii=False,sort_keys=True)))
for k,v in sorted(r['uder']['resources'].items()):c.execute('insert into r38_source_inventory values(?,?,?)',('UDer1.1:'+k,'Actual pinned nodes and parent edges traversed at predeclared German, French, Spanish, Italian and Russian pilot seeds.',json.dumps({a:b for a,b in v.items() if a!='selected'},sort_keys=True)))
for k,v in sorted(r['cldf'].items()):c.execute('insert into r38_source_inventory values(?,?,?)',(k,'Read original concept/language/form rows, not just repository metadata. IE-CoR cognate rows read separately. No inferred IPM.',json.dumps(v,sort_keys=True)))
for e in r['selected_glemm']:
 l,w,rel=e['lang'],e['seed'],e['related'];use='scope-checked formal candidate' if (w,rel) in [('вотировать','вотирование'),('märtyrer','märtyrertod')] else 'suggestion_only_not_admitted'
 c.execute('insert into r38_structural_pointer values(?,?,?,?,?,?,?)',('GLeMM2',l,w,rel,'undirected structural suggestion',json.dumps(e,ensure_ascii=False,sort_keys=True),use))
for k,v in sorted(r['uder']['resources'].items()):
 for e in v['selected']:
  a,b=e['parent'],e['child']
  interp='not_electoral: votive concerns a vow; do not transfer a political-vote sense' if (a,b)==('вотум','вотивный') else ('unsupported_parent_do_not_use' if a=='тировать' else ('confirmed_action_noun_relation' if (a,b)==('вотировать','вотирование') else 'structural_search_candidate_only'))
  c.execute('insert into r38_structural_pointer values(?,?,?,?,?,?,?)',('UDer1.1:'+k,v['lang'],a,b,'parent_to_child',json.dumps(e,ensure_ascii=False,sort_keys=True),interp))
for k,vs in sorted(r['cldf_rows'].items()):
 for a in vs:c.execute('insert into r38_crosslingual_pointer values(?,?,?,?,?,?,?)',(k,a['id'],a['language'],a['concept'],a['form'],a['cognate_set'],a['loan_rating']))
assert c.execute("select distinct cognate_set from r38_crosslingual_pointer where source='iecor' and sense='head' and lang in ('English','Spanish','Latin')").fetchall()==[('6432',)]
assert c.execute("select count(distinct lang) from r38_crosslingual_pointer where source='ids' and sense='sell' and lang!='Latin'").fetchone()==(6,)
f='candidate:la:votum:PWN30:00183505-n';c.execute('insert into candidate_method_preflight values(?,?,?,?)',(f,'No authoritative vote-family found by full method and D423 search; §27 neutral national adaptation, §28 noun/verb distinction. Latin votum participle not automatically a new family.','D423 has no independent vot family; R19 voveo/voveō is one historical lookup with two source spellings.','proceed'))
c.execute('insert into root_boundary_gate values(?,?,?,?,?,?)',(f,'vot','голосование / выраженный при голосовании выбор','Duden Votum: votum, participle of vovere; https://www.duden.de/rechtschreibung/Votum','pass','No lexical suffix of Interal is established inside provisional vot-. Historical Latin participial ending is not itself a lexical Interal affix. National verbs and action nouns must be checked separately.'))
for k,rw in sorted(r['frequency_receipts'].items()):
 l,w=k.split(':');bl=c.execute('select first_id,n,git_blob from d426_public_search_block where language=? and path=?',(l,rw['path'])).fetchone();assert bl and bl[0]<=rw['ordinal']<bl[0]+bl[1] and bl[2]==rw['git_blob']
 if l!='ru':continue
 c.execute('insert into candidate_frequency_work_order values(?,?,?)',(f,l,w))
 role,why={'вотировать':('verb_primary_hypothesis_below_0.5','The only positive approved observation is 0.02205; even allocating every occurrence to voting cannot meet the verb threshold of 0.5 IPM. Do not assign frequency of unrelated голосовать.'),
 'вотирование':('confirmed_derivational_intake_not_primary','GLeMM and two UDer sources identify the action-noun relation. Present in RuWaC at 0.157016. The -ние action noun is not an unsuffixed primary equivalent under §27. No new family solely from this edge.'),
 'вотум':('possible_noun_not_a_proven_ballot_sense','At least one corpus exceeds 3 in the total lemma; parliamentary approval or confidence is not automatically every voting choice. Do not treat other corpora missing as zero.')}[w]
 c.execute('insert into r38_national_operand values(?,?,?,?,?,?)',('00183505-n',l,w,role,json.dumps(rw,ensure_ascii=False,sort_keys=True),why))
rw=r['martyrertod_frequency'];bl=c.execute('select first_id,n,git_blob from d426_public_search_block where language=? and path=?',('de',rw['path'])).fetchone();assert bl and bl[0]<=rw['ordinal']<bl[0]+bl[1] and rw['git_blob']==bl[2]
c.execute('insert into r38_national_operand values(?,?,?,?,?,?)',('10296832-n','de','Märtyrertod','documented_compound_lexical_intake_not_person_primary',json.dumps(rw,ensure_ascii=False,sort_keys=True),'Religious martyr + death; Duden verifies the compound, unlike the personal noun. Found above zero in five approved German lists, but a word for death is not a primary noun for a person.'))
assert not c.execute('select 1 from family where id=?',(f,)).fetchone();assert c.execute('select count(*) from current_boundary_eligible_family').fetchone()==(136,)
assert c.execute("select count(*) from current_candidate_source_disposition where latest_disposition='individual_source_sense_review_outstanding'").fetchone()==(103,)
for key in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+key+' except select * from main.'+key).fetchall()
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
c.commit();c.close();print('SHA256',hashlib.file_digest(open(dst,'rb'),'sha256').hexdigest())
