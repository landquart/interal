"""Scope-sensitive Italian decisions and R7 control tests; do not treat missing evidence as a language-wide negative."""
import json,sqlite3,zlib,gzip,hashlib,pathlib,math,sys
from family_primary import sid,digest
D={'mare':('candidate:la:mare:concepticon:1474',836,'09426788-n',1192,'a388fe160e6265dd9afb0cd73727a087c5dd85a477b75b0f9f4fe963384f9c77',[1,2,3,4,7,9,10,11,13,14,15,16,19,20,21,23,24,25,28,29,31,32]),'notte':('candidate:la:nox:PWN30:15167027-n',4203,'15167027-n',2640,'6f00604e61f902e59c6d4bf6f7d8d50a87c9bc510af5e44c96e96cc776066ada',[0,1,3,4,6,8,9,10,11,13,14,15,17,18,19,20])}
def run(db,panel,freq,raw):
 d=sqlite3.connect(db);d.execute('pragma foreign_keys=on');d.execute('begin');j=json.load(open(panel));sha=digest(freq);assert sha=='db0bc31733152c7987ec90df39b6be0dbedb7d044e3c5ded6de79999bb2e8113'
 files=json.load(open(freq));N=54662045;z=1.96;lower={}
 for w,(f,line,scope,pop,ph,yes) in D.items():
  a=j[w];n=len(a['sample']);assert n==60 and a['M']==pop and hashlib.sha256(json.dumps([v[:2] for v in a['sample']],ensure_ascii=False,separators=(',',':')).encode()).hexdigest()==ph
  k=len(yes);q=k/n;lo=(q+z*z/(2*n)-z*math.sqrt(q*(1-q)/n+z*z/(4*n*n)))/(1+z*z/n)*pop*1e6/N
  assert lo>=3 and lo<=next(x[w] for x in files.values() if w in x)
  assert d.execute("select 1 from exact_target_nomination where family=? and lang='it' and word=? and target_synset=?",(f,w,scope)).fetchone()
  mid='pwn-primary:it:'+sid(f,scope,w);lex='source-lexeme:'+sid('it',w,line)
  d.execute("insert into history(id,family,language,lexeme,word,pos,sense,role,disposition) values(?,?,'it',?,?,'noun',?,'primary','verified_primary_scope')",(mid,f,lex,w,scope))
  d.execute('insert into member_attestation values(?,?,?,?,?,?,?,?)',(mid,'INC:official:part0-1199',ph,sha,None,None,'noun','primary'))
  d.execute("insert into primary_operand_scope values(?,?,'it',?,'n')",(mid,f,scope));d.execute('insert into step1_primary_verdict values(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(mid,f,'it','n',scope,'INC',N,pop,n,k,json.dumps(yes),lo,3,ph,'not_applicable_to_waterbody_or_night_as_temporal_entity'))
  d.execute("update national_search_passport set registered_primary=1,action='count_registered_primary_at_its_exact_scope' where family=? and lang='it' and pos='n'",(f,))
  lower[w]=round(lo,6)
 d.execute('create table scoped_primary_counterreading(family text references family,lang text,word text,line integer,target_scope text,word_scope text,reason text,primary key(family,lang,line,target_scope,word_scope)) without rowid')
 for l,w,ln in [('en','femur',17590),('fr','fémur',27251),('es','fémur',126904),('it','femore',19905)]:
  assert d.execute('select 1 from rg_article_'+l+' where line=? and w=? and pos="noun"',(ln,w)).fetchone() and d.execute('select 1 from rg_wn where l=? and w=? and synset="05573895-n"',(l,w)).fetchone()
  d.execute('insert into scoped_primary_counterreading values(?,?,?,?,?,?,?)',('candidate:la:femur:PWN30:05562249-n',l,w,ln,'05562249-n','05573895-n','thighbone_is_not_the_entire_thigh_other_readings_not_rejected'))
 d.execute('create table national_sound_correspondence(family text references family,language text,slot text,source_lexeme text,observation text,treatment text,evidence text,primary key(family,language,slot)) without rowid')
 d.execute('insert into national_sound_correspondence values(?,?,?,?,?,?,?)',('candidate:la:nox:PWN30:15167027-n','it','medial_consonant_cluster','notturno','/tt/ versus /kt/','attested_local_assimilation_not_a_new_normative_form_by_itself','Treccani, Enciclopedia dell’Italiano, Lettere doppie: https://www.treccani.it/enciclopedia/lettere-doppie_(Enciclopedia-dell%27Italiano)/; Kaikki it:6003 and native vowel evidence are separate'))
 # Same pinned Italian source: extra headword capture for newly admitted nouns. Do not conflate variants/sound slots.
 raw=pathlib.Path(raw);pin=d.execute("select v from rg_meta where k='kaikki_it'").fetchone()[0];assert digest(raw)==pin
 with gzip.open(raw,'rb') as rr:
  for w,(_,ln,*_) in sorted(D.items(),key=lambda x:x[1][1]):
   off,size=d.execute("select off,nbytes from rg_article_it where line=? and w=?",(ln,w)).fetchone();rr.seek(off);obj=json.loads(rr.read(size));assert obj['word']==w and obj['pos']=='noun'
   for idx,v in enumerate(obj.get('sounds',[])):
    if v.get('ipa') and v.get('form',w)==w:d.execute('insert or ignore into pronunciation_observation values(?,?,?,?,?,?,?,?)',('it',w,ln,'noun',str(obj.get('etymology_number','')),idx,v['ipa'],json.dumps(v.get('tags',[]))))
 assert d.execute("select count(*) from membership_register where kind='primary'").fetchone()==(153,)
 assert d.execute('select count(*) from current_national_v2').fetchone()==(39,)
 assert not d.execute('pragma foreign_key_check').fetchall();d.commit();print(lower,digest(db))
if __name__=='__main__':run(*sys.argv[1:])
