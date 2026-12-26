"""Integrate beyond IDS/WFL by preserving exact named adjective donor, actual local sense, and attested parent formation."""
import json,zlib,sqlite3,struct,sys,collections
from pathlib import Path
from family_primary import digest,sid
S={
'femor':('femorālis','femur','бедро (часть ноги)','femoral','thigh','02726017-a','05562249-n','-āl-','Kaikki:en:159419+MorphyNet:en:19560',[('en','femoral',159419),('fr','fémoral',117654),('it','femorale',19906)]),
'urb':('urbānus','urbs','город','urban','city','02821071-a','08524735-n','-ān-','EtymDB2:348124+Kaikki:it:6576',[('en','urban',1748),('fr','urbain',4323),('it','urbano',6576)]),
'noct':('nocturnus','nox','ночь','nocturnal','night','02931826-a','15167027-n','-urn-','WFL:26414:26263:534',[('en','nocturnal',10615),('fr','nocturne',7643),('it','notturno',6003)]),
'equ':('equīnus','equus','лошадь','equine','horse','02721547-a','02374451-n','-īn-','EtymDB2:187328',[('en','equine',24869),('fr','équin',99198),('it','equino',7269)]),
'fel':('fēlīnus','fēlēs','кошка (домашняя или дикая)','feline','cat','02881888-a','02121620-n','-īn-','EtymDB2:334276',[('en','feline',39622),('es','felino',119401),('it','felino',19737)])}
def apply(db,leads):
 assert digest(db)=='87aad2b919d5526898d7436b2f4948c7a74b99a446660f8e146f131e3e5734da'
 c=sqlite3.connect(db);c.row_factory=sqlite3.Row;c.execute('pragma foreign_keys=on');c.execute('begin');G=json.load(open(leads))
 c.execute('create table named_wordnet_path(v5_family text,donor_lang text,donor text,child_synset text,target_synset text,relation text,en_child text,en_parent text,national_words text,primary key(v5_family,donor_lang,donor,child_synset,target_synset,relation,en_child,en_parent)) without rowid')
 for f,dl,dw,cs,ps,rel,w,p,lg in G:c.execute('insert or ignore into named_wordnet_path values(?,?,?,?,?,?,?,?,?)',(f,dl,dw,cs,ps,rel,w,p,json.dumps(lg,ensure_ascii=False)))
 c.execute("create table nonids_family_target(family text primary key references family,etymon text,target_synset text,source_formation text,classification text)")
 for root,(donor,base,target,w,p,cs,ps,aff,src,words) in S.items():
  matches=[x for x in G if x[1:8]==['la',donor,cs,ps,'\\',w,p]];assert matches
  assert not c.execute('select 1 from legacy180_family where label=?',(root,)).fetchone() and not c.execute('select 1 from family where target=? or form=?',(target,root)).fetchone()
  if src.startswith('EtymDB2:'):
   n=int(src.split(':')[1].split('+')[0]);assert c.execute('select 1 from rg_ededge where n=?',(n,)).fetchone()
  f='candidate:la:'+base+':PWN30:'+ps;c.execute('insert into family values(?,?,?,?)',(f,root,target,'source_defined_candidate_unstandardized'));c.execute('insert into nonids_family_target values(?,?,?,?,?)',(f,base,ps,src,'type_not_established_by_derivatives_alone'))
  for l,cw,line in words:
   r=c.execute('select * from rg_article_'+l+' where line=? and w=? and pos="adj"',(line,cw)).fetchone();assert r and any(cw in x[8].get(l,[]) for x in matches)
   srcwn=c.execute("select src from rg_wn where l=? and w=? and synset=? order by src limit 1",(l,cw,cs)).fetchone()[0]
   m='d427:model:'+sid(f,l,aff);mid='d427:binding:'+sid(f,l,cw,cs);sense=srcwn+':'+cs+':'+cw
   c.execute('insert into model values(?,?,?)',(m,f,l));c.execute('insert into entry values(?,?,?,?,?,?,?,?,?,?)',(mid,m,'source-lexeme:'+sid(l,cw,line),sense,cw,None,'step1_reading_trace',m,aff,json.dumps([base,donor,cw],ensure_ascii=False)))
   pin=c.execute('select v from rg_meta where k=?',('kaikki_'+l,)).fetchone()[0];c.execute('insert into member_attestation values(?,?,?,?,?,?,?,?)',(mid,'nonIDS:specific_form_and_sense',f'k:{l}:{line}',pin,src,'PWN30:'+ps,'adj','binding'))
   for role,source,loc in [('native_dictionary_article','Kaikki:'+pin,str(line)),('native_sense',srcwn,cs),('parent_concept','PWN30',ps),('formation_source',src,base+'→'+donor)]+[('named_adjective_witness','v5',x[0]) for x in matches if cw in x[8].get(l,[])]:
    c.execute('insert or ignore into step1_reading_trace values(?,?,?,?)',(mid,role,source,loc))
   rr=c.execute('select routes from rg_word_'+l+' where w=?',(cw,)).fetchone()[0];assert rr
   for sh,j in struct.iter_unpack('>BI',rr):
    blob=c.execute('select git from rg_memberblock where lang=? and sh=?',(l,sh)).fetchone()[0];c.execute('insert into step1_reading_trace values(?,?,?,?)',(mid,'candidate_address_not_membership','v5:'+blob,f'members/{l}/{sh:02x}.json.gz:{j}'))
 assert not c.execute('pragma foreign_key_check').fetchall();c.commit();print(digest(db))
if __name__=='__main__':apply(*sys.argv[1:])
