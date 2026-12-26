"""Integrate a reverse pass that starts from attested source-language models, not the v5 family bucket.
Use only scoped, reviewed national readings; earlier queue and bindings untouched.
"""
import json,sqlite3,pathlib,zlib,collections,struct,sys
from family_primary import sid,digest
K={
('02427334-v','00228283-n'):('abol','упразднять закон, обычай или институт','abolition'),
('02499629-v','01160342-n'):('pun','наказывать за проступок','punishment'),
('00957378-v','06744396-n'):('defin','определять значение слова или выражения','definition'),
('02271137-v','01099436-n'):('invest','вкладывать денежные средства','investment'),
('01063695-v','07186148-n'):('invit','приглашать к участию или присутствию','invitation')}
# child, POS-matching article; source-attested first significant suffix. -iss- in abolissement/investissement is the documented inflectional stem.
CA={('en','abolition'):(503,'-tion'),('fr','abolition'):(64,'-tion'),('fr','abolissement'):(91606,'-ment'),('it','abolizione'):(5009,'-zione'),('en','punishment'):(12786,'-ment'),('fr','punition'):(25522,'-tion'),('it','punizione'):(4197,'-zione'),('en','definition'):(981,'-ition'),('fr','définition'):(11328,'-tion'),('it','definizione'):(10355,'-zione'),('en','investment'):(1844,'-ment'),('fr','investissement'):(31372,'-ment'),('it','investimento'):(25017,'-mento'),('en','invitation'):(35094,'-ation'),('fr','invitation'):(5316,'-ation'),('es','invitación'):(10359,'-ción')}
def apply(db,infile):
 assert digest(db)=='5d715c15509cf04b5c160fe5944041f2cb8c8c8336c056fbf80c4785bfef8017';c=sqlite3.connect(db);c.row_factory=sqlite3.Row;c.execute('pragma foreign_keys=on');c.execute('begin')
 c.execute('create table reverse_source_input(dl text,donor text,parent_synset text,child_synset text,en_child text,en_parent text,role text,language text,source_rows text,primary key(dl,donor,parent_synset,child_synset,en_child,en_parent,role,language)) without rowid')
 n=0
 for dl,dw,ps,cs,ew,ep,kind,lg in json.load(open(infile)):
  for l,rs in lg.items():c.execute('insert or ignore into reverse_source_input values(?,?,?,?,?,?,?,?,?)',(dl,dw,ps,cs,ew,ep,kind,l,json.dumps(rs,ensure_ascii=False)))
  if dl!='la' or (ps,cs) not in K:continue
  root,tar,word=K[ps,cs];f='candidate:la:'+dw+':PWN30:'+ps
  if ew!=word or c.execute('select 1 from family where id=?',(f,)).fetchone():continue
  assert not c.execute('select 1 from family where form=? or target=?',(root,tar)).fetchone() and not c.execute('select 1 from legacy180_family where label=?',(root,)).fetchone()
  c.execute('insert into family values(?,?,?,?)',(f,root,tar,'common_named_source_native_morphology_candidate_not_final_form'))
  c.execute('insert into nonids_family_target values(?,?,?,?,?)',(f,dw,ps,'local_morphology+direct_wordnet_lexical_pointer+shared_named_source','no_automatic_ordinary_or_hybrid_classification'))
  for l,rs in sorted(lg.items()):
   for pa,w,pp,cp,af,side,i,ln,ti in rs:
    assert (l,w) in CA;cl,form=CA[l,w]
    assert pp=='v' and cp=='n' and side=='suffix' and ti is not None
    if not c.execute('select 1 from rg_word_'+l+' where w=? and routes is not null',(w,)).fetchone():continue
    assert c.execute('select 1 from rg_article_'+l+' where w=? and pos="noun" and line=?',(w,cl)).fetchone()
    assert c.execute('select 1 from rg_article_'+l+' where w=? and pos="verb" and line=?',(pa,ln)).fetchone()
    src=c.execute('select src from rg_wn where l=? and w=? and synset=? order by src limit 1',(l,w,cs)).fetchone()[0]
    se=src+':'+cs+':'+w;mid='reverse:binding:'+sid(f,l,se);m='reverse:model:'+sid(f,l,form)
    if c.execute('select 1 from entry where id=?',(mid,)).fetchone():continue
    c.execute('insert or ignore into model values(?,?,?)',(m,f,l));c.execute('insert into entry values(?,?,?,?,?,?,?,?,?,?)',(mid,m,'source-lexeme:'+sid(l,w,cl),se,w,None,'step1_reading_trace',m,form,json.dumps([pa,w],ensure_ascii=False)));pin=c.execute('select v from rg_meta where k=?',('kaikki_'+l,)).fetchone()[0]
    c.execute('insert into member_attestation values(?,?,?,?,?,?,?,?)',(mid,'local_native_direction_and_scoped_reading',f'k:{l}:{cl}',pin,f'k:{l}:{ln}','PWN30:'+ps,'noun','binding'))
    for ro,so,lo in [('parent_article_named_origin','Kaikki:'+pin,f'{ln}:{ti}'),('child_article','Kaikki:'+pin,str(cl)),('local_formative','MorphyNet',str(i)),('scoped_national_reading',src,cs),('target_concept','PWN30',ps)]:
     c.execute('insert into step1_reading_trace values(?,?,?,?)',(mid,ro,so,lo))
    for sh,j in struct.iter_unpack('>BI',c.execute('select routes from rg_word_'+l+' where w=?',(w,)).fetchone()[0]):
     gb=c.execute('select git from rg_memberblock where lang=? and sh=?',(l,sh)).fetchone()[0];c.execute('insert into step1_reading_trace values(?,?,?,?)',(mid,'candidate_address_not_membership','v5:'+gb,f'members/{l}/{sh:02x}.json.gz:{j}'))
    n+=1
    # A suffixed action noun is a derivative, not a confirmed primary by semantic equivalence alone (p.27).
    c.execute('insert or ignore into scoped_primary_counterreading values(?,?,?,?,?,?,?)',(f,l,w,cl,cs,cs,'deverbal_suffix_relative_to_candidate_not_primary_in_this_reading_retains_derivative_membership'))
 print('admitted',n,'out_of_reviewed',len(CA),flush=True);assert n>=1 and n<=len(CA) and not c.execute('pragma foreign_key_check').fetchall();c.commit();print(n,digest(db))
if __name__=='__main__':apply(*sys.argv[1:])
