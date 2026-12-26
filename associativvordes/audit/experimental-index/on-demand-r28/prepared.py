"""Local-only accelerator; publish code, not any generated DB. Python 3.11+."""
from engine import *
import bz2,zipfile,zlib,xml.etree.ElementTree as ET,struct,tempfile,shutil,time,csv
from probe import WIK,FIX,LANG3,check
APP=0x44565032
FORMAT='1'
def identity(p):
 p=Path(p).resolve();s=p.stat();return [str(p),s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def pack(x):return zlib.compress(data(x).encode(),1)
def unpack(b):return json.loads(zlib.decompress(b))
class Prepared:
 def __init__(self,e,path,building=False):
  self.e=e;self.ds={};p=Path(path)
  if building:p.mkdir(mode=0o700,parents=False,exist_ok=True)
  if p.is_symlink() or not p.is_dir() or p.stat().st_uid!=os.getuid() or p.stat().st_mode&0o077:raise ValueError('use dedicated private (0700) prepared directory')
  if p.resolve().is_relative_to(e.root.resolve()):raise ValueError('no writable research index inside v5')
  self.root=p.resolve()
 def info(self,k,l):
  e=self.e
  if k=='v5':
   paths=[x[0] for x in e.q.execute('select path from v5_evidence_shard where path like ? order by path',('members/'+l+'/%',))]
   if len(paths)!=256:raise ValueError('shard scope incomplete')
   return [identity(e.root/p) for p in paths],R28
  if k=='morphynet':
   p,h=e.q.execute('select source_file,source_sha256 from six_language_morphynet_r18 where lang=?',(l,)).fetchone();return [identity(Path(e.resources[k])/p)],h
  if k=='kaikki':return [identity(Path(e.resources[k])/(l+'.gz'))],WIK[l]
  return [identity(e.resources[k])],FIX[k]
 def file(self,k,l):return self.root/(k+'-'+l+'.sqlite')
 def token(self,k,l,st,pin):
  # Parser identity is shared for this module; frozen D423 anchors only restrict the Kaikki projection.
  return sha(data([FORMAT,digest(__file__),k,l,st,pin,D423 if k=='kaikki' else None]).encode())
 def db(self,k,l):
  p=self.file(k,l)
  if not p.exists():return None
  if p.is_symlink() or p.stat().st_uid!=os.getuid() or p.stat().st_mode&0o077:raise ValueError('untrusted prepared file')
  st,pin=self.info(k,l);tk=self.token(k,l,st,pin)
  old=self.ds.get((k,l));ident=identity(p)
  if old and old[:2]==(tk,ident):return old[2]
  db=sqlite3.connect(p.as_uri()+'?mode=ro&immutable=1',uri=True)
  if db.execute('pragma application_id').fetchone()[0]!=APP or db.execute('select token from meta').fetchone()!=(tk,):
   db.close();raise ValueError('stale or foreign prepared source: run prepare_sources.py for '+k+'/'+l)
  if old:old[2].close()
  self.ds[k,l]=(tk,ident,db);return db
 def build(self,k,l):
  st,pin=self.info(k,l);tk=self.token(k,l,st,pin);p=self.file(k,l);start=time.monotonic()
  if p.exists():
   if p.is_symlink() or p.stat().st_uid!=os.getuid() or p.stat().st_mode&0o077:raise ValueError('unsafe existing prepared file')
   t=sqlite3.connect(p.as_uri()+'?mode=ro',uri=True)
   try:
    if t.execute('pragma application_id').fetchone()[0]!=APP:raise ValueError('refuse unrelated file')
    if t.execute('select token from meta').fetchone()==(tk,):return [k,l,'unchanged',p.stat().st_size,round(time.monotonic()-start,3)]
   finally:t.close()
  if shutil.disk_usage(p.parent).free<128*1024**2:raise ValueError('less than 128 MiB free; choose a different private directory')
  if k!='v5':check(st[0][0],pin)
  fd,tmp=tempfile.mkstemp(dir=self.root,prefix='.building-');os.close(fd);db=sqlite3.connect(tmp)
  try:
   db.execute('pragma application_id='+str(APP));db.execute('pragma journal_mode=off');db.execute('pragma synchronous=off')
   if k=='v5':
    db.execute('create table loc(h integer primary key,coords blob not null)');by={}
    for u in st:
     path=Path(u[0]).relative_to(self.e.root);sh=int(path.name[:2],16)
     for j,(_,r) in enumerate(self.e.flat(str(path))):
      by.setdefault(zlib.crc32(r['word'].encode()),bytearray()).extend(struct.pack('>BI',sh,j))
    db.executemany('insert into loc values(?,?)',by.items())
   if k=='kaikki':
    db.execute('create table lex(w text,entry blob)');anchors={x[0] for x in self.e.d.execute("select distinct word from record_path where language=? and active=1 and disposition='catalogue'",(l,))};lens=sorted({len(x) for x in anchors})
    with gzip.open(st[0][0],'rb') as f:
     for n,b in enumerate(f,1):
      o=json.loads(b);w=o.get('word','')
      if o.get('lang_code')!=l or not any(k0<=len(w) and w[-k0:] in anchors for k0 in lens):continue
      ss=[(v['id'],v['glosses'][-1]) for v in o.get('senses',[]) if v.get('id') and v.get('glosses') and not(v.get('form_of') or v.get('alt_of') or set(v.get('tags',[]))&{'obsolete','archaic','form-of','abbreviation','alternative','no-gloss'})]
      if ss:db.execute('insert into lex values(?,?)',(w,pack([canonical_pos(o.get('pos')),n,ss,o.get('etymology_templates',[]),o.get('etymology_text','')])))
    db.execute('create index lex_w on lex(w)')
   if k=='glemm':
    db.execute('create table g(n integer primary key,p text,pp text,w text,cp text,gloss text)')
    with zipfile.ZipFile(st[0][0]) as zipf,zipf.open('GLeMM/'+LANG3[l]+'/defs.tsv.bz2') as h,bz2.BZ2File(h) as f:
     for n,b in enumerate(f,1):
      v=b.decode().rstrip('\r\n').split('\t')
      if len(v)==9:db.execute('insert into g values(?,?,?,?,?,?)',(n,*v[:4],v[7]))
    db.execute('create index g_w on g(w)')
   if k=='ruwordnet':
    db.execute('create table ru(s text primary key,w text,rels blob)')
    for _,v in ET.iterparse(st[0][0],events=('end',)):
     if v.tag!='sense' or v.find('derived_from') is None:continue
     db.execute('insert into ru values(?,?,?)',(v.get('id'),v.get('name','').lower(),pack([(p.get('id'),p.get('name','').lower()) for p in v.findall('derived_from/sense')])));v.clear()
    db.execute('create index ru_w on ru(w)')
   if k=='morphynet':
    db.execute('create table morph(p text,w text,pp text,cp text,n integer)')
    with open(st[0][0],encoding='utf-8') as f:db.executemany('insert into morph values(?,?,?,?,?)',((*t[:4],n) for n,t in enumerate(csv.reader(f,delimiter='\t'),1) if len(t)>=4))
    db.execute('create index pair on morph(p,w)')
   if self.info(k,l)[0]!=st:raise ValueError('inputs changed during build')
   db.execute('create table meta(token text)');db.execute('insert into meta values(?)',(tk,));db.commit()
   if db.execute('pragma quick_check').fetchone()!=('ok',):raise ValueError('prepared DB integrity failure')
   db.close();os.replace(tmp,p)
  finally:
   db.close()
   if os.path.exists(tmp):os.unlink(tmp)
  return [k,l,'built',p.stat().st_size,round(time.monotonic()-start,3)]
def pdb(e,k,l):return e.prepared.db(k,l) if getattr(e,'prepared',None) else None
def rurows(db,w):
 return [(s,unpack(b)) for s,b in db.execute('select s,rels from ru where w=? order by rowid',(w,))]
def growdb(db,n):
 r=db.execute('select p,pp,w,cp,gloss from g where n=?',(n,)).fetchone()
 return [*r[:4],'','','',r[4],''] if r else []
