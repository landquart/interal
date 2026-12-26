"""D427 r4. Direct step-1 inputs supplied on p.28 of the methodology, never inferred from v5 labels."""
import json,sqlite3,sys,zlib,struct,unicodedata
from family_primary import digest,sid
PDF='libfile_7cf59cd316b481919a9d056a6c68f8a5'
# form, language, national parent (source line/sense offset), child, source line/sense, formative.
E=[('atom','en','atom',11848,0,'atomic',21737,0,'-ic'),('atom','fr','atome',6332,0,'atomique',91286,0,'-ique'),('atom','es','átomo',126701,0,'atómico',126580,0,'-ico'),('atom','it','atomo',26565,0,'atomico',13604,0,'-ico'),('atom','ru','атом',4796,0,'атомный',5740,0,'-ный'),('test','en','test',11375,1,'tester',74770,0,'-er')]
def norm(s):return unicodedata.normalize('NFC',s.replace('\u0301','')).strip('-').split('<')[0]
def build(p):
 assert digest(p)=='3e99888ded5f6ce995dc754b811b4928380dfbf5ca5a1225a1d9f2a978c6d20f'
 d=sqlite3.connect(p);d.row_factory=sqlite3.Row;d.execute('pragma foreign_keys=on');d.execute('begin')
 d.execute('create table step1_target(family text primary key references family,document text,page integer,evidence text)')
 d.execute('create table step1_reading_trace(member text references entry(id), role text,source text,locator text, primary key(member,role,source,locator)) without rowid')
 for root,target in [('atom','атом'),('test','тест')]:
  assert not d.execute('select * from family where form=?',(root,)).fetchone() and not d.execute('select 1 from legacy180_family where label=?',(root,)).fetchone()
  f='method:p28:'+root;d.execute('insert into family values(?,?,?,?)',(f,root,target,'documented_methodology_candidate_not_normative_selection'));d.execute('insert into step1_target values(?,?,28,?)',(f,PDF,'form_and_meaning_explicit_in_primary_POS_examples'))
 def art(l,line,slot,w):
  x=d.execute('select * from rg_article_'+l+' where line=? and w=?',(line,w)).fetchone();assert x
  ss,ts,_=json.loads(zlib.decompress(d.execute('select b from rg_block_'+l+' where id=?',(x['blk'],)).fetchone()[0]))[x['idx']]
  assert ss[slot][0]==slot;return ss[slot][1],x['pos'],ts
 for root,l,parent,pl,pi,w,cl,ci,aff in E:
  f='method:p28:'+root;ps,pp,pt=art(l,pl,pi,parent);cs,cp,ct=art(l,cl,ci,w);assert pp=='noun'
  assert any(norm(x.get('3',''))==norm(parent) and norm(x.get('4',''))==norm(aff) if n=='ety' and x.get('2')==':af' else n in ('af','suf','suffix','affix') and norm(x.get('2',''))==norm(parent) and norm(x.get('3',''))==norm(aff) for _,n,x in ct)
  sense=cs;wn=None
  if root=='atom' and l in ('fr','es','it'):
   # Ambiguous one-word translation "atomic" is NOT the sense discriminator.
   wn=('OMW14:fra' if l=='fr' else 'OMW14:mcr' if l=='es' else 'OMW14:ita')
   for term,sy in [(parent,'14619225-n'),(w,'02884619-a')]:assert d.execute('select 1 from rg_wn where l=? and src=? and w=? and synset=?',(l,wn,term,sy)).fetchone()
   sense=wn+':02884619-a:'+w
  if l=='it':assert d.execute("select 1 from rg_ededge where n=524110 and t='inh' and child=643975").fetchone()
  if root=='test':
   assert d.execute("select 1 from rg_wn where src='PWN30' and sense='tester%1:18:00::' and synset='10068234-n'").fetchone()
   # The administering person, not the canopy, coin or armour readings of other articles.
  mid='method:binding:'+sid(f,l,w,sense);mo='method:model:'+sid(f,l,aff)
  d.execute('insert or ignore into model values(?,?,?)',(mo,f,l));d.execute('insert into entry values(?,?,?,?,?,?,?,?,?,?)',(mid,mo,'source-lexeme:'+sid(l,w,cl),sense,w,None,'step1_reading_trace',mo,aff,json.dumps([parent,w],ensure_ascii=False)))
  pin=d.execute('select v from rg_meta where k=?',('kaikki_'+l,)).fetchone()[0]
  d.execute('insert into member_attestation values(?,?,?,?,?,?,?,?)',(mid,'step1:direct_native_derivation',f'k:{l}:{cl}:{ci}',pin,f'k:{l}:{pl}:{pi}',ps,cp,'binding'))
  proofs=[('child_formation','kaikki',f'k:{l}:{cl}:{ci}'),('parent_reading','kaikki',f'k:{l}:{pl}:{pi}')]
  if wn:proofs+= [('target_child_sense',wn,'02884619-a'),('target_parent_sense',wn,'14619225-n')]
  if l=='it':proofs.append(('parent_origin','EtymDB2.1','524110'))
  for role,src,loc in proofs:d.execute('insert into step1_reading_trace values(?,?,?,?)',(mid,role,src,loc))
  # Point into actual index; this is a word address, not an equation of its v5 ID with the candidate.
  w0=d.execute('select routes from rg_word_'+l+' where w=?',(w,)).fetchone();assert w0 and w0[0]
  for sh,j in struct.iter_unpack('>BI',w0[0]):
   h=d.execute('select git from rg_memberblock where lang=? and sh=?',(l,sh)).fetchone()[0]
   d.execute('insert into step1_reading_trace values(?,?,?,?)',(mid,'candidate_address_not_membership','v5:'+h,f'members/{l}/{sh:02x}.json.gz:{j}'))
  # Existing dictionary evidence supports a direct same-family reading; no primary frequency claim.
  pid='method:primary-candidate:'+sid(f,l,ps)
  d.execute("insert into history(id,family,language,lexeme,word,pos,sense,role,disposition) values(?,?,?,?,?,?,?,'primary_candidate','sense_frequency_not_established')",(pid,f,l,'source-lexeme:'+sid(l,parent,pl),parent,pp,ps))
 assert not d.execute('pragma foreign_key_check').fetchall()
 assert d.execute('select count(*) from reviewed_derivative_route').fetchone()[0]==8188
 d.commit();print(d.execute('select count(*) from national_reading_set').fetchone()[0],digest(p))
if __name__=='__main__':build(sys.argv[1])
