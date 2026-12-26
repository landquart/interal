from r28geometry import *
import shutil
T={'de':'FreeLing/Morphy','fr':'FreeLing/Lefff','es':'FreeLing/Spanish Resource Grammar','it':'FreeLing/Morph-it!','ru':'OpenCorpora 0.92 r417150 (pymorphy3 dictionary-only)'}
CTL={'de':{'nest':('Nest','IDS 194-3-580-1','bird nest')},'fr':{'dent':('dent','IDS 171-4-270-1','tooth')},'es':{'remos':('remo','IDS 176-10-850-1; FreeLing remos=N plural of remo','oars')},'it':{'mano':('mano','IDS 170-4-330-1','hand')},'ru':{'зов':('зов','RuWordNet 115174-N-138844','call/summons to come'),'гам':('гам','RuWordNet 125849-N-171258','hubbub/noise of voices')}}
def ident(path):return hashlib.file_digest(Path(path).open('rb'),'sha256').hexdigest()
base=Path('/tmp/d424-path-r27.sqlite');o=sqlite3.connect(base.as_uri()+'?mode=ro',uri=True);P=Path('/tmp/d424-five-r28.sqlite');assert not P.exists()
shutil.copyfile(base,P);q=sqlite3.connect(P);q.executescript('''create table inflection_geometry_r28(shard text references v5_evidence_shard(path),ordinal integer,component_ordinal integer,evidence_ordinal integer,language text,native_start integer,native_end integer,native_stem_end integer,pos text,source_analysis_hash text,independent_lexicon text,parallel_component_parse integer,component_standalone_reading integer,alternative_full_word_reading integer, primary key(shard,ordinal,component_ordinal,evidence_ordinal));create table scoped_false_friend_r28(shard text,ordinal integer,component_ordinal integer,evidence_ordinal integer,reference_lemma text,reference_source text,reference_sense text,scope text,primary key(shard,ordinal,component_ordinal,evidence_ordinal),foreign key(shard,ordinal,component_ordinal,evidence_ordinal) references inflection_geometry_r28(shard,ordinal,component_ordinal,evidence_ordinal));create table inflection_summary_r28(language text primary key,geometry text,strict_confirmation text,protected_count integer);create table inflection_source_lock_r28(source text primary key,revision text, sha256 text, bytes integer);''')
# Native offsets belong to the public v5 word, not a redistributed corpus or dictionary table.
controls=collections.Counter()
for l in lg:
 st=json.load(open('/tmp/r28-stats-'+l+'.json'));v=json.load(open('/tmp/r28-verified-'+l+'.json'));rows=json.load(open('/tmp/r28-ok-'+l+'.json'))
 for path,j,ci,ei,fid,lid,w,sf,a,e,old,alt,stand,accepted,whole in rows:
  if old:continue
  assert not o.execute('select 1 from weak_inflection_witness where language=? and surface_family_id=? and lemma_id=?',(l,fid,lid)).fetchone()
  le,stem,suf,p,tag,ln,file,ev=accepted[0];assert a<len(stem)<e and w==stem+suf and nr(w[a:e])==sf
  ah=hashlib.sha256(json.dumps(accepted,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
  q.execute('insert into inflection_geometry_r28 values(?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(path,j,ci,ei,l,a,e,len(stem),p,ah,T[l],int(alt),int(stand),int(whole)))
  if not alt and len(stem)-a==1 and w[a:e].lower() in CTL[l]:
   lemma,src,me=CTL[l][w[a:e].lower()];q.execute('insert into scoped_false_friend_r28 values(?,?,?,?,?,?,?,?)',(path,j,ci,ei,lemma,src,me,'this literal path on the specified inflected analysis alone does not establish the named lexical reading; other evidence and word senses unchanged'));controls[l]+=1
 q.execute('insert into inflection_summary_r28 values(?,?,?,?)',(l,json.dumps(st),json.dumps(v),controls[l]))
for l,lang in lg.items():
 for a in json.loads((root.parents[1]/'data/morphology-evidence/sources/locks'/('morphynet-'+lang+'.json')).read_bytes())['artifacts']:
  if a['format']=='morphynet_inflection':q.execute('insert into inflection_source_lock_r28 values(?,?,?,?)',(a['url'],a['revision'],a['sha256'],a['bytes']))
for f,(rev,url,n,h) in json.load(open('/tmp/r28-freeling-inputs.json')).items():q.execute('insert into inflection_source_lock_r28 values(?,?,?,?)',(url,rev,h,n))
for l in ('de','fr','it','es'):
 fp=Path('/tmp/r28-'+l+'-tagset.dat');q.execute('insert into inflection_source_lock_r28 values(?,?,?,?)',(f'https://raw.githubusercontent.com/TALP-UPC/FreeLing/{rev}/data/{l}/tagset.dat',rev,ident(fp),fp.stat().st_size))
m=Path('/workspace/scratch/61b362d85208/interal643-recovery-input/ru-late-originals/analyzer/pymorphy3_dicts_ru/data')
for fn in ['meta.json','gramtab-opencorpora-int.json','paradigms.array','suffixes.json','words.dawg','grammemes.json']:
 fp=m/fn;q.execute('insert into inflection_source_lock_r28 values(?,?,?,?)',('OpenCorpora/'+fn,'417150',ident(fp),fp.stat().st_size))
q.commit();assert not q.execute('pragma foreign_key_check').fetchall() and q.execute('pragma integrity_check').fetchone()==('ok',)
print(q.execute('select language,count(*),count(distinct shard||char(9)||ordinal),sum(parallel_component_parse),sum(alternative_full_word_reading) from inflection_geometry_r28 group by language').fetchall(),controls)
N=NT=0
for name, in o.execute("select name from sqlite_master where type='table'"):
 NT+=1
 for x,y in itertools.zip_longest(o.execute(f'select * from "{name}"'),q.execute(f'select * from "{name}"')):assert x==y;N+=1
assert o.execute('select count(*) from weak_inflection_witness').fetchone()==(4329,)
print('unchanged',NT,N);q.close();out=Path('/tmp/d424-five-r28.zip')
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:z.write(P,'d424-index.sqlite')
print(ident(out),out.stat().st_size)
