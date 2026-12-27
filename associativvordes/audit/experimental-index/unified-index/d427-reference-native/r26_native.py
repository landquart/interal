"""Install a potential ordinary family and two exact R19 dispositions, preserving existing identities and separate national chains."""
import pathlib,json,hashlib,sqlite3,sys,shutil,gzip,math
BASE='1fce8fdecdc89c94b0344f39e6d697d5a41dc33c0a108a0fc4e4357e4e462ee1'
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def sid(*v):return hashlib.sha256(json.dumps(v,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
def wl(k,n):
 z=1.96;p=k/n;return(p+z*z/(2*n)-z*math.sqrt(p*(1-p)/n+z*z/(4*n*n)))/(1+z*z/n)
def run(src,out,p):
 assert sha(src)==BASE and not pathlib.Path(out).exists();r=json.loads(gzip.decompress(pathlib.Path(p).read_bytes()));f=r['family_id'];s=r['target_synset']
 assert set(r['primary'])=={'fr','es','it'} and set(r['incomplete_primary_with_lexical_derivative'])=={'en','de','ru'}
 with open(src,'rb') as a,open(out,'xb') as b:shutil.copyfileobj(a,b)
 d=sqlite3.connect(out);d.execute('pragma foreign_keys=on');d.execute('begin immediate')
 assert not d.execute('select 1 from family where id=? or form=?',(f,'aliment')).fetchone()
 d.execute('insert into family values(?,?,?,?)',(f,'aliment',r['target'],'R26 potential ordinary per p24, not a normative spelling or a final score'))
 d.execute('insert into r25_candidate_family values(?,?,?,?,?,?)',(f,r['historical_key'],s,r['candidate_stage'],None,json.dumps(r,ensure_ascii=False,sort_keys=True)))
 for l,v in sorted(r['primary'].items()):
  w=v['word'];ipm=v['scope_lower_ipm'];assert ipm>=3
  num=v['k'] if l=='fr' else wl(v['k'],v['n'])*v['frame_size'];assert abs(num*1e6/v['denominator']-ipm)<1e-10
  mid='r26:primary:'+sid(f,l,w,s);lex='OMW14:'+l+':'+s+':'+w
  d.execute("insert into history(id,family,language,lexeme,word,pos,sense,gloss,role,disposition) values(?,?,?,?,?,'noun',?,?,'primary','verified_primary_scope')",(mid,f,l,lex,w,s,r['target']))
  d.execute('insert into primary_operand_scope values(?,?,?,?,?)',(mid,f,l,s,'n'));d.execute('insert into recovery_primary_receipt values(?,?,?,?,?,?,?,?)',(mid,f,l,w,s,v['corpus'],ipm,v['sample_hash']))
  d.execute('insert into r25_family_national_status values(?,?,?,?,?,?)',(f,l,'noun',mid,None,'full_primary_do_not_count_national_associative_chain'))
 for l,v in sorted(r['incomplete_primary_with_lexical_derivative'].items()):
  dx=v['one_associable_lexical_derivative'];w=dx['word'];component=dx['first_component'];a=dx['search'];b=d.execute('select first_id,n,git_blob from d426_public_search_block where language=? and path=?',(l,a['path'])).fetchone();assert b and b[0]<=a['ordinal']<b[0]+b[1] and b[2]==a['git_blob'] and any(ipm>0 for _,ipm in a['positive_ipm'])
  model='r26:model:'+sid(f,l,component);member='r26:binding:'+sid(f,l,w,s);lex=dx['source_lexeme'];reading='r26:reading:'+sid(w,l,s,dx['source_lexeme'])
  assert l=='en' or dx['national_chain']==[w]
  d.execute('insert into model values(?,?,?)',(model,f,l));d.execute('insert into entry values(?,?,?,?,?,?,?,?,?,?)',(member,model,lex,reading,w,'относящийся к пище или питанию организма; конкретное пищевое чтение','R26:documented_national_meaning_and_formation',model,component,json.dumps(dx['national_chain'],ensure_ascii=False)))
  d.execute('insert into r25_family_national_status values(?,?,?,?,?,?)',(f,l,'noun',None,member,'no_qualifying_national_primary_in_audited_target_inventory_verified_lexical_derivative'))
 d.execute('create table r26_source_disposition(target_synset text,donor_language text,donor_form text,existing_family text references family,decision text,proof text,primary key(target_synset,donor_language,donor_form),foreign key(target_synset,donor_language,donor_form) references r21_source_sense(target_synset,donor_language,donor_form)) without rowid')
 found=d.execute("select h.id,h.language,h.word,h.sense from history h where h.family='et11:family:sent' and h.role='primary' and h.sense='01771535-v' order by h.language").fetchall()
 assert [(l,w) for _,l,w,_ in found]==[('es','sentir'),('fr','sentir'),('it','sentire')]
 d.execute('insert into r26_source_disposition values(?,?,?,?,?,?)',('01771535-v','la','sentīre','et11:family:sent','existing_native_family_exact_target_no_new_root',json.dumps({'actual_identical_native_readings':found,'no_inference_that_N_and_V_both_pass':True},ensure_ascii=False)))
 d.execute('insert into r26_source_disposition values(?,?,?,?,?,?)',('05245906-n','grc','πῶρος',None,'wrong_Greek_homonym_for_pore',json.dumps({'R19_donor_id':878246,'R19_edges_common_last':221526,'wrong_sense':'porous tufa/stone, not an opening in skin','distinct_passage_donor':105934,'checked_languages':'EN pore · DE Pore · FR pore · ES poro · IT poro · RU по́ра; no attribution of these words to the stone gloss','sources':['https://atlas.perseus.tufts.edu/dictionaries/entry/urn%3Acite2%3Ascaife-viewer%3Adictionaries.v1%3Alsj-n92004/','https://atlas.perseus.tufts.edu/dictionaries/entry/urn%3Acite2%3Ascaife-viewer%3Adictionaries.v1%3Alsj-n85807/','https://www.treccani.it/vocabolario/poro_res-899e9062-002a-11de-9d89-0016357eee51/']},ensure_ascii=False)))
 d.execute("""create view r26_current_source_status as select p.*,case when q.decision is not null then q.decision when p.donor_language='la' and p.donor_form='alimentum' and p.target_synset='07570720-n' then 'six_language_potential_ordinary_profile_in_native_family' else p.stage1_disposition end latest_disposition from r25_current_source_status p left join r26_source_disposition q using(target_synset,donor_language,donor_form)""")
 assert d.execute("select count(*) from r26_current_source_status where latest_disposition='individual_source_sense_review_outstanding'").fetchone()==(180,)
 assert [d.execute('select count(*) from '+t).fetchone()[0] for t in ('family','model','entry')]==[139,4085,8283]
 assert d.execute("select count(*) from membership_register where kind='primary'").fetchone()==(179,)
 assert d.execute("select kind,count(*) from membership_register where family=? and active=1 group by kind order by kind",(f,)).fetchall()==[('binding',3),('primary',3)]
 assert not d.execute('pragma foreign_key_check').fetchall() and d.execute('pragma integrity_check').fetchone()==('ok',)
 d.commit();d.close();print('R26',sha(out))
if __name__=='__main__':run(*sys.argv[1:])
