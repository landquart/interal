import json,sqlite3,hashlib,shutil,zipfile,collections,pathlib,unicodedata,sys
d=sqlite3.connect('file:d423.sqlite?mode=ro',uri=True);base=pathlib.Path('/tmp/d424-r22.sqlite')
o=sqlite3.connect(base.as_uri()+'?mode=ro',uri=True);D=json.load(open('/tmp/r23-glemm-local.json'))
J={'de':[0,2],'fr':[0,1,7,17,20,27,28,39,40,46,48,51,78,96,100,102,103,104,113,116,117,118,286,287,321,323,325,326,328],'es':[0,9,11,23,27,28,29,30,35,45,53,73,82,93,106,107,108],'it':[0,2,3,5,6,7,11,18,20,30,38,41,44],'ru':[13,27,35,58,64,95,100,109,114,115,116,117],'en':[75,149,150,183,184,286,292,299,308,396,403,515,538,546,566]}
R={13:'арха',27:'тенс',35:'форм',58:'юдиц',64:'волю',95:'стан',100:'верс',109:'фунд',114:'тенс',115:'ордин',116:'моци',117:'фект'}
def norm(s):return ''.join(c for c in unicodedata.normalize('NFD',s.lower()) if unicodedata.category(c)!='Mn')
pm={'verb':'V','noun':'N','adj':'A','adjective':'A','adv':'R','adverb':'R'}
rows=[];C=collections.Counter();G=collections.Counter();addr=set()
for l,ls in D.items():
 for i,(n,w,p,cp,pp,g,le,ps,ad) in enumerate(ls):
  if len(ps)!=1:continue
  id,fam,pg,form=ps[0];oldpos=d.execute('select original_pos from record_path where id=?',(id,)).fetchone()[0]
  if pm.get(oldpos)!=pp:continue
  if d.execute('select 1 from record_path where family=? and language=? and word=?',(fam,l,w)).fetchone() or o.execute('select 1 from derivative_reading_r22 where root=? and lang=? and child=?',(fam,l,w)).fetchone():continue
  G[l]+=1
  if i not in J[l]:continue
  native=R[i] if l=='ru' else form
  if not (norm(native) in norm(p) and norm(native) in norm(w)):print('skip form',l,i,native);continue
  rid=f'GLeMM2:{l}:{n}';C[l]+=1;rows.append((rid,l,fam,w,cp,id,p,pp,form,native,n,hashlib.sha256(g.encode()).hexdigest()))
  for path,ch,pa in ad:addr.add((rid,path,ch,pa))
print(G,C,'total',len(rows),'words',len({(r[1],r[3]) for r in rows}),'families',len({r[2] for r in rows}),'locators',len(addr))
# Only the published identifiers/statuses and definition fingerprints, not glosses or unrestricted word-pair dumps.
P=pathlib.Path('/tmp/d424-r23.sqlite');assert not P.exists()
shutil.copyfile(base,P);s=sqlite3.connect(P)
s.executescript('create table derivative_definition_reading_r23(id text primary key,lang text,root text,child text,child_pos text,d423_parent_id text,parent text,parent_pos text,parent_correspondence text,retained_native_form text,definition_source_row integer,definition_sha256 text);create index lookup_derivative_r23 on derivative_definition_reading_r23(lang,child,root);create table derivative_definition_locator_r23(id text references derivative_definition_reading_r23(id),shard text, child_ordinal integer,parent_ordinal integer,primary key(id,shard,child_ordinal,parent_ordinal));')
s.executemany('insert into derivative_definition_reading_r23 values(?,?,?,?,?,?,?,?,?,?,?,?)',rows);s.executemany('insert into derivative_definition_locator_r23 values(?,?,?,?)',sorted(addr));s.commit()
assert s.execute('pragma integrity_check').fetchone()==('ok',) and not s.execute('pragma foreign_key_check').fetchall()
import itertools
names=[r[0] for r in o.execute("select name from sqlite_master where type='table'")];N=0
for n in names:
 for x,y in itertools.zip_longest(o.execute(f'select * from "{n}"'),s.execute(f'select * from "{n}"')):assert x==y;N+=1
print('unchanged',len(names),N)
s.close()
with zipfile.ZipFile('/tmp/d424-r23.zip','w',zipfile.ZIP_DEFLATED,compresslevel=9) as zz:zz.write(P,'d424-index.sqlite')
print(hashlib.sha256(pathlib.Path('/tmp/d424-r23.zip').read_bytes()).hexdigest())
