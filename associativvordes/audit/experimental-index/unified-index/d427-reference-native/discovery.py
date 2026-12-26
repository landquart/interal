"""Persist project-level candidate queue and only individually checked direct national-model bindings. No string grouping -> acceptance."""
import sqlite3,json,zlib,struct,sys,collections,pathlib
from family_primary import digest,sid
# target: per-language source-article+specific sense, exact WordNet adjective synset where indicated, national formative.
DATA={
'cerebr':('cerebrum','1583','мозг','02688974-a',None, [('en','cerebral',15647,0,'-al'),('fr','cérébral',27437,0,'-al'),('es','cerebral',1857,0,'-al'),('it','cerebrale',51840,0,'-ale')]),
'nas':('nasus','1221','нос','02978781-a',None,[('en','nasal',29590,0,'-al'),('fr','nasal',4462,0,'-al'),('es','nasal',3805,0,'-al')]),
'lun':('luna','1313','Луна','02757316-a','lunaris',[('en','lunar',11415,0,'-ar'),('fr','lunaire',95653,0,'-aire'),('it','lunare',77128,0,'-are')]),
'digit':('digitus','1303','палец руки','02713096-a','digitalis',[('en','digital',1909,0,'-al'),('fr','digital',267,0,'-al'),('es','digital',194,0,'-al')]),
'circul':('circulus','1467','круг','02040652-a','circularis',[('en','circular',30213,1,'-ar'),('fr','circulaire',28014,0,'-aire'),('it','circolare',76932,0,'-are')]),
'mur':('murus','933','стена здания','02879424-a','muralis',[('en','mural',54845,0,'-al'),('es','mural',6484,0,'-al'),('it','murale',173457,0,'-ale')])}
def apply(db,leads,paths):
 assert digest(db)=='b4c8511a17e7de024d36c1fe475e568db6f576757a8dc987574d162512a4d336'
 d=sqlite3.connect(db);d.row_factory=sqlite3.Row;d.execute('pragma foreign_keys=on');d.execute('begin')
 pool=json.load(open(leads));wf=json.load(open(paths));by=collections.defaultdict(set)
 d.execute('create table donor_concept_lead(donor_language text,donor text,concept text,v5_id text, languages text,source_step text,primary key(donor_language,donor,concept,v5_id)) without rowid')
 for f,dl,w,ci,gl,la,eq,dx in pool:
  by[(dl,w,ci)].add(f);d.execute('insert into donor_concept_lead values(?,?,?,?,?,?)',(dl,w,ci,f,json.dumps(sorted(dx)),'named_donor+IDS+derived_heads_not_membership'))
 assert len(by)==403
 d.execute('create table root_discovery(family text primary key references family,donor text,concepticon text,priority_stage text,scope_note text)')
 for root,(parent,ci,target,wn,latin,ms) in DATA.items():
  matches=[(l,w,i) for l,w,i in by if l=='la' and w==parent and (i==ci or root=='nas')]
  assert len(matches)==1;dl,w,ci=matches[0]
  f='candidate:la:'+parent+':concepticon:'+ci
  assert not d.execute('select id from family where form=?',(root,)).fetchone() and not d.execute('select label from legacy180_family where label=?',(root,)).fetchone()
  d.execute('insert into family values(?,?,?,?)',(f,root,target,'input_candidate_not_normatively_standardized'))
  d.execute('insert into root_discovery values(?,?,?,?,?)',(f,parent,ci,'candidate_for_ordinary_or_hybrid_check','not an approved class; primary POS and scope must be reviewed by language'))
  history=None
  if latin:
   history,=[x for x in wf if x['donor']==parent and x['concept']==ci and x['child']==latin]
  for l,word,line,slot,aff in ms:
   row=d.execute('select * from rg_article_'+l+' where line=? and w=? and pos="adj"',(line,word)).fetchone();assert row;ss,t,et=json.loads(zlib.decompress(d.execute('select b from rg_block_'+l+' where id=?',(row['blk'],)).fetchone()[0]))[row['idx']];assert ss[slot][0]==slot
   src,sy=d.execute('select src,synset from rg_wn where l=? and w=? and synset=? order by src limit 1',(l,word,wn)).fetchone();sense=src+':'+sy+':'+word
   # Article+specific lexical sense checked against target, exact donor/formation recorded in local source(s).
   # ID of original source-reading retained separately even when generic translation spans several meanings.
   mo='discovery:model:'+sid(f,l,aff);mid='discovery:binding:'+sid(f,l,word,sense);lex='source-lexeme:'+sid(l,word,line)
   d.execute('insert into model values(?,?,?)',(mo,f,l))
   chain=([parent,latin,word] if latin and (l,word)!=('it','murale') else [parent,word])
   d.execute('insert into entry values(?,?,?,?,?,?,?,?,?,?)',(mid,mo,lex,sense,word,None,'step1_reading_trace',mo,aff,json.dumps(chain,ensure_ascii=False)))
   pin=d.execute('select v from rg_meta where k=?',('kaikki_'+l,)).fetchone()[0]
   d.execute('insert into member_attestation values(?,?,?,?,?,?,?,?)',(mid,'scoped_donor_and_relation',f'k:{l}:{line}:{slot}',pin,'Concepticon:'+ci,src+':'+wn,'adj','binding'))
   for role,source,pointer in [('dictionary_article','kaikki:'+pin,f'k:{l}:{line}:{slot}'),('defined_reading',src,wn),('historical_base_meaning','IDS:Concepticon',ci)]+([('latin_formation','WFL',':'.join(history['wfl'][:3]))] if history else []):
    d.execute('insert into step1_reading_trace values(?,?,?,?)',(mid,role,source,pointer))
   for sh,j in struct.iter_unpack('>BI',d.execute('select routes from rg_word_'+l+' where w=?',(word,)).fetchone()[0]):
    blob=d.execute('select git from rg_memberblock where lang=? and sh=?',(l,sh)).fetchone()[0];d.execute('insert into step1_reading_trace values(?,?,?,?)',(mid,'candidate_address_not_membership','v5:'+blob,f'members/{l}/{sh:02x}.json.gz:{j}'))
   if root=='cerebr' and l=='it':d.execute("insert into step1_reading_trace values(?,?,?,?)",(mid,'native_parent_to_source','kaikki','k:it:6173:0'))
   if root=='cerebr' and l=='es':d.execute("insert into step1_reading_trace values(?,?,?,?)",(mid,'native_parent_to_source','kaikki','k:es:5897:0'))
 assert d.execute("select count(*) from entry").fetchone()[0]==8229 and not d.execute('pragma foreign_key_check').fetchall()
 d.commit();print(digest(db))
if __name__=='__main__':apply(*sys.argv[1:])
