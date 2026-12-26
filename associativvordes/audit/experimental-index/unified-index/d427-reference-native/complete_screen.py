"""Second breadth pass through every WFL candidate. Target-specific senses are explicitly pinned, not guessed from spelling."""
import sqlite3,json,zlib,re,collections,sys,unicodedata,struct
from family_primary import digest,sid
def norm(s):return ''.join(x for x in unicodedata.normalize('NFD',s.casefold()) if not unicodedata.combining(x))
# Select one explicit semantic relation; unmatched pairs remain candidates. No automated target/adoption judgment.
SEM={('astrum','STAR','astralis'):('astr','звезда','02802976-a'),('mare','SEA','marinus'):('mar','море','02887899-a'),('linea','LINE','linearis'):('line','линия','00658259-a'),('lupus','WOLF','lupinus'):('lup','волк','02758124-a'),('poena','PUNISHMENT','poenalis'):('poen','наказание','02779420-a'),('femina','WOMAN','femininus'):('femin','женщина','01484083-a'),('frater','BROTHER','fraternus'):('frater','брат','00291471-a'),('lapis','STONE OR ROCK','lapidarius'):('lapid','камень','02829238-a'),('glacies','ICE','glacialis'):('glaci','лёд','02736015-a')}
def run(db,ordinary,hybrid,wfl,write=False):
 d=sqlite3.connect(db);d.row_factory=sqlite3.Row;d.execute('pragma foreign_keys=on');d.execute('begin')
 d.execute('create table if not exists potential_input_path(donor_language text,donor text,concept text,v5_family text, screening_route text, direct_langs text,derivative_lead_langs text,primary key(donor_language,donor,concept,v5_family,screening_route)) without rowid')
 for path,mode in [(ordinary,'ordinary_discovery_only'),(hybrid,'hybrid_discovery_only')]:
  for f,dl,w,ci,gl,la,eq,dx in json.load(open(path)):
   if mode.startswith('hybrid'):assert any(len(set(eq)-{l})>=4 for l in dx)
   else:assert len(dx)>=3
   d.execute('insert into potential_input_path values(?,?,?,?,?,?,?)',(dl,w,ci,f,mode,json.dumps(sorted(eq)),json.dumps(sorted(dx))))
 d.execute('create table wfl_path_review(donor text,concept text,parent_id text,child_id text,rule text,disposition text,number_of_verified_languages integer,primary key(donor,concept,parent_id,child_id,rule)) without rowid')
 stats=collections.Counter();accepted=[]
 for x in json.load(open(wfl)):
  dl,ci,tar,lt=x['donor'],x['concept'],x['target'],x['child'];a,b,rule,af=x['wfl'];key=SEM.get((dl,tar,lt));rs={}
  if len(x['langs'])<3:disp='fewer_than_three_named_languages_in_this_source_only'
  elif not key:disp='exact_target_not_curated_in_this_pass'
  else:
   root,target,wn=key;disp='fewer_than_three_individually_anchored_languages'
   # Test origin-specific adjective formation, a sense-specific independent lexical pointer and exact native base consonant sequence.
   for l,words in x['langs'].items():
    for w,fid in words:
     if w!=w.lower() or not norm(w).startswith(root):continue
     eq=d.execute("select src,synset from rg_wn where l=? and w=? and synset=? order by src limit 1",(l,w,wn)).fetchone()
     if not eq:continue
     aa=d.execute('select * from rg_article_'+l+' where w=? and pos="adj"',(w,)).fetchall()
     if len(aa)!=1:continue
     ar=aa[0];ss,ts,et=json.loads(zlib.decompress(d.execute('select b from rg_block_'+l+' where id=?',(ar['blk'],)).fetchone()[0]))[ar['idx']]
     if not et or not re.search(r'(?<![a-z])'+re.escape(lt)+r'(?![a-z])',norm(et)):continue
     # Require at least one address of the exact preserved spelling, not a casefold alternative.
     rr=d.execute('select routes from rg_word_'+l+' where w=?',(w,)).fetchone()
     if not rr or not rr[0]:continue
     # Two projections of the same source are not two witnesses.
     rs.setdefault((l,w),(eq[0],ar['line'],fid))
   if len({l for l,w in rs})>=3:disp='scoped_route_ready'
  if disp=='scoped_route_ready':
   root,target,wn=key;f='candidate:la:'+dl+':concepticon:'+ci
   if d.execute('select 1 from legacy180_family where label=?',(root,)).fetchone():disp='historical_family_requires_existing_id'
   elif d.execute("select 1 from family where form=? or target=?",(root,target)).fetchone():disp='existing_family_or_target_no_duplicate'
   else:
    d.execute("insert into family values(?,?,?,?)",(f,root,target,'input_candidate_not_normatively_standardized'));d.execute('insert into root_discovery values(?,?,?,?,?)',(f,dl,ci,'WFL_direct_formation_and_national_specific_senses','unclassified_potential; never infer absence of direct equivalent'))
    for (l,w),(src,line,vf) in sorted(rs.items()):
     # Preserve WFL historical first suffix; not the entire surface string after the stem.
     m='discovery:model:'+sid(f,l,'WFL:'+af);mid='discovery:binding:'+sid(f,l,w,wn);se=src+':'+wn+':'+w
     d.execute('insert or ignore into model values(?,?,?)',(m,f,l));d.execute('insert into entry values(?,?,?,?,?,?,?,?,?,?)',(mid,m,'source-lexeme:'+sid(l,w,line),se,w,None,'step1_reading_trace',m,'WFL:-'+af,json.dumps([dl,lt,w],ensure_ascii=False)))
     d.execute('insert into member_attestation values(?,?,?,?,?,?,?,?)',(mid,'WFL+named_source+wordnet',f'{a}:{b}:{rule}',digest_for_WFL,'Concepticon:'+ci,wn,'adj','binding'))
     for r,so,v in [('lexical_target_reading',src,wn),('specific_native_article','Kaikki',f'k:{l}:{line}'),('word_formation','WFL',f'{a}:{b}:{rule}'),('named_family','v5',vf)]:d.execute('insert into step1_reading_trace values(?,?,?,?)',(mid,r,so,v))
     for sh,j in struct.iter_unpack('>BI',d.execute('select routes from rg_word_'+l+' where w=?',(w,)).fetchone()[0]):
      blob,=d.execute('select git from rg_memberblock where lang=? and sh=?',(l,sh)).fetchone();d.execute('insert into step1_reading_trace values(?,?,?,?)',(mid,'candidate_address_not_membership','v5:'+blob,f'members/{l}/{sh:02x}.json.gz:{j}'))
    accepted.append((root,target,sorted(rs)));disp='added_native_scoped_models_not_category_adoption'
  stats[disp]+=1;d.execute('insert into wfl_path_review values(?,?,?,?,?,?,?)',(dl,ci,a,b,rule,disp,len({l for l,w in rs})))
 print(dict(stats),accepted)
 assert not d.execute('pragma foreign_key_check').fetchall()
 if write:d.commit()
 else:d.rollback()
if __name__=='__main__':
 digest_for_WFL=digest(sys.argv[5]);run(*sys.argv[1:5],write=len(sys.argv)>6 and sys.argv[6]=='apply')
