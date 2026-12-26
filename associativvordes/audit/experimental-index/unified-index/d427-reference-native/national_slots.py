"""Reference-concept lookup on the same six panels. Alternatives are not presumed relatives, and rates are never inherited across POS."""
import sqlite3,json,sys,pathlib,collections,tarfile,xml.etree.ElementTree as ET
T={'cerebr':'05481095-n','nas':'05598147-n','lun':'09358358-n','digit':'05566504-n','circul':'13873502-n','mur':'04546855-n','astr':'09444100-n','frater':'09876454-n','line':'13863771-n','mar':'09426788-n','atom':'14619225-n'}
def run(db,folder):
 c=sqlite3.connect(db);c.execute('pragma foreign_keys=on');c.execute('begin');A=pathlib.Path(folder)
 tm=collections.defaultdict(set)
 for f,form in c.execute("select id,form from family where id like 'method:p28:%' or id in(select family from root_discovery)"):
  if form in T:tm[T[form]].add(f)
  elif form=='test':
   for sy in ('07197021-n','00786458-v'):tm[sy].add(f)
 for f,s in c.execute('select family,target_synset from nonids_family_target'):tm[s].add(f)
 M=dict(x.strip().split('\t') for x in open(A/'cili-map.tsv') if x.strip());de={z.get('id'):M.get(z.get('ili')) for z in ET.parse(tarfile.open(A/'odenet.txz').extractfile('odenet-1.4/deWordNet.xml')).iter('Synset')}
 c.execute('create table exact_target_nomination(family text references family,lang text,pos text,target_synset text,word text,source text,native_synset text,native_reading text,primary key(family,lang,pos,target_synset,word,source,native_synset,native_reading)) without rowid')
 for l,w,pos,src,sy,rr,n in c.execute('select l,w,pos,src,synset,sense,native_ref from rg_wn'):
  k=sy if src=='PWN30' or src.startswith('OMW14:') else de.get(sy) if src=='OdeNet14' else n if src=='RuWordNet-ILI' else None
  if k not in tm or pos.lower() not in ('n','v'):continue
  for f in sorted(tm[k]):c.execute('insert or ignore into exact_target_nomination values(?,?,?,?,?,?,?,?)',(f,l,pos.lower(),k,w,src,sy,rr or ''))
 c.execute('create table national_search_passport(family text references family, lang text,pos text,applicability text,exact_nominations integer,registered_primary integer,registered_derivatives integer,action text, primary key(family,lang,pos)) without rowid')
 for f in sorted(set().union(*tm.values())):
  for l in ('en','de','fr','es','it','ru'):
   for p in ('n','v'):
    app=any(f in v and k.endswith('-'+p) for k,v in tm.items());nr=c.execute('select count(distinct word) from exact_target_nomination where family=? and lang=? and pos=?',(f,l,p)).fetchone()[0];pr=c.execute("select count(*) from history where family=? and language=? and pos in (?,?) and role='primary'",(f,l,p,{'n':'noun','v':'verb'}[p])).fetchone()[0]
    dr=c.execute('select count(*) from national_reading_member where family=? and language=?',(f,l)).fetchone()[0];action='not_a_direct_POS_for_this_selected_concept' if not app else 'count_registered_primary_at_its_exact_scope' if pr else 'seek_primary_evidence_no_automatic_confirmation'
    c.execute('insert into national_search_passport values(?,?,?,?,?,?,?,?)',(f,l,p,'applicable' if app else 'not_applicable_to_selected_entity',nr,pr,dr,action))
 assert c.execute('select count(*) from national_search_passport').fetchone()[0]==17*6*2
 c.commit();print('scoped sources',c.execute('select count(*) from exact_target_nomination').fetchone()[0])
if __name__=='__main__':run(*sys.argv[1:])
