"""Install a potential hybrid profile in the native family/model/entry/history structure. No normative spelling, per-word score, or universal absence is inferred."""
import pathlib,json,hashlib,sqlite3,sys,shutil,math
BASE='679434d001c510110ffe541b8f739ce72f70c3e17568cf3cc6e0b6525764ad63'
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def sid(*v):return hashlib.sha256(json.dumps(v,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
def wl(k,n):
 z=1.96;p=k/n;return(p+z*z/(2*n)-z*math.sqrt(p*(1-p)/n+z*z/(4*n*n)))/(1+z*z/n)
def run(src,out,rcpt):
 assert sha(src)==BASE and not pathlib.Path(out).exists();r=json.loads(pathlib.Path(rcpt).read_bytes());f=r['family_id'];target=r['target_synset'];q=r['primary_receipts']
 assert set(q)=={'en','fr','es','it'} and r['normative_form'] is None and r['candidate_stage'].startswith('potential_hybrid')
 with open(src,'rb') as a,open(out,'xb') as b:shutil.copyfileobj(a,b)
 d=sqlite3.connect(out);d.execute('pragma foreign_keys=on');d.execute('begin immediate')
 assert not d.execute('select id from family where id=? or form=?',(f,'autumn')).fetchone()
 assert d.execute("select 1 from r20_candidate_review where donor='autumnus' and target_synset=?",(target,)).fetchone()
 d.execute('insert into family values(?,?,?,?)',(f,r['display_label'],r['target'],'R25 potential hybrid, methodology p24; label is a donor-based search handle; normative form NOT selected'))
 d.execute('create table r25_candidate_family(family text primary key references family,donor text,target_synset text,status text,normative_form text,review text not null,foreign key(donor,target_synset) references r20_candidate_review(donor,target_synset)) without rowid')
 d.execute('insert into r25_candidate_family values(?,?,?,?,?,?)',(f,r['donor_form'],target,r['candidate_stage'],None,json.dumps(r,ensure_ascii=False,sort_keys=True)))
 d.execute('create table r25_family_national_status(family text references family,language text,applicable_part text not null,primary_member text,derivative_member text references entry,stage1_status text not null,primary key(family,language)) without rowid')
 for l,v in sorted(q.items()):
  w=v['lemma'];ipm=v['floor'];assert ipm>=3
  if l=='en':
   hist=d.execute("select lower_ipm from r23_primary_review where donor='autumnus' and target_synset=? and language='en' and native_family is null",(target,)).fetchone();assert hist and abs(hist[0]-ipm)<1e-10
  elif l=='fr':assert v['confirmed']==152 and v['inspected']==175 and abs(v['confirmed']*1e6/v['denominator']-ipm)<1e-10
  else:assert abs(v['frame_M']*wl(v['confirmed'],v['inspected'])*1e6/v['denominator']-ipm)<1e-10
  mid='r25:primary:'+sid(f,l,w,target);lex={'en':'PWN30:autumn%1:28:00::','fr':'OMW14-FR:15236859-n:automne','es':'OMW14-ES:15236859-n:otoño','it':'OMW14-IT:15236859-n:autunno'}[l]
  d.execute("insert into history(id,family,language,lexeme,word,pos,sense,gloss,role,disposition) values(?,?,?,?,?,'noun',?,?,'primary','verified_primary_scope')",(mid,f,l,lex,w,target,'осень как сезон между летом и зимой'))
  d.execute('insert into primary_operand_scope values(?,?,?,?,?)',(mid,f,l,target,'n'))
  d.execute('insert into recovery_primary_receipt values(?,?,?,?,?,?,?,?)',(mid,f,l,w,target,v['source'],ipm,v['sample_hash']))
  d.execute('insert into r25_family_national_status values(?,?,?,?,?,?)',(f,l,'noun',mid,None,'full_primary_do_not_count_national_associative_chain'))
 d.execute("update r23_primary_review set native_family=? where donor='autumnus' and target_synset=? and language='en'",(f,target))
 g=r['german_derivative'];a=g['search_address'];bl=d.execute('select first_id,n,git_blob from d426_public_search_block where language=? and path=?',('de',a['path'])).fetchone();assert bl and bl[0]<=a['ordinal']<bl[0]+bl[1] and bl[2]==a['git_blob']
 assert g['national_chain']==['autumnal'] and g['formation']=='-al' and a['positive_ipm']==[['normative/dlexdb.lemma.cleaned_ipm6.json',0.057226]]
 model='r25:model:'+sid(f,'de','-al');member='r25:binding:'+sid(f,'de','autumnal',target,'herbstlich');d.execute('insert into model values(?,?,?)',(model,f,'de'))
 d.execute('insert into entry values(?,?,?,?,?,?,?,?,?,?)',(member,model,'Duden:autumnal','Duden:autumnal:herbstlich:season','autumnal',g['sense'],'Duden:autumnal|dlexDB:R25',model,'-al',json.dumps(g['national_chain'])))
 d.execute('insert into r25_family_national_status values(?,?,?,?,?,?)',(f,'de','noun',None,member,'no_qualifying_national_primary_in_audited_target_inventory_verified_lexical_derivative'))
 d.execute('insert into r25_family_national_status values(?,?,?,?,?,?)',(f,'ru','noun',None,None,'different_direct_base_osen_no_confirmed_derivative_counted'))
 d.execute("""create view r25_current_source_status as select p.*,case when p.donor_language='la' and p.donor_form='autumnus' and p.target_synset='15236859-n' then 'six_language_potential_hybrid_profile_in_native_family' else p.current_disposition end stage1_disposition from r24_current_source_status p""")
 assert [d.execute('select count(*) from '+t).fetchone()[0] for t in ('family','model','entry')]==[138,4082,8280]
 assert d.execute("select count(*) from membership_register where kind='primary'").fetchone()==(176,)
 assert d.execute('select count(*) from r25_family_national_status where primary_member is not null').fetchone()==(4,)
 assert d.execute("select count(*) from membership_register where family=? and kind='primary' and active=1",(f,)).fetchone()==(4,)
 assert d.execute("select count(*) from membership_register where family=? and kind='binding' and active=1",(f,)).fetchone()==(1,)
 assert d.execute('pragma integrity_check').fetchone()==('ok',) and not d.execute('pragma foreign_key_check').fetchall()
 d.commit();d.close();print('R25',sha(out))
if __name__=='__main__':run(*sys.argv[1:])
