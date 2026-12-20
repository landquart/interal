#!/usr/bin/env python3
"""Read official Stack Exchange April 2024 .7z dumps, one site at a time.
The output document unit is a single untruncated post; thread_id + parent_url
retain the links. We select questions first and their eligible answers; eligible
replies may be left out when sampling or excluded as incompatible.
"""
from pathlib import Path
import collections, ctypes as C, hashlib, io, json, os, re, sqlite3, sys
from lxml import etree,html
import zstandard as Z
P=Path(__file__).resolve().parent
W = re.compile(r"[^\W\d_]+(?:[’'][^\W\d_]+)*|\d+(?:[.,]\d+)*")
AI = re.compile(r'\b(?:chatgpt|openai|ai[- ]generated|as an ai language model|google translate|machine[- ]translated)\b',re.I)
a=C.CDLL('libarchive.so.13')
def bind(name,args,ret):
 f=getattr(a,name);f.argtypes=args;f.restype=ret;return f
ptr=C.c_void_p
new=bind('archive_read_new',[],ptr)
supportf=bind('archive_read_support_filter_all',[ptr],C.c_int)
support7z=bind('archive_read_support_format_7zip',[ptr],C.c_int)
op=bind('archive_read_open_filename',[ptr,C.c_char_p,C.c_size_t],C.c_int)
nxt=bind('archive_read_next_header',[ptr,C.POINTER(ptr)],C.c_int)
err=bind('archive_error_string',[ptr],C.c_char_p)
epath=bind('archive_entry_pathname',[ptr],C.c_char_p)
read=bind('archive_read_data',[ptr,ptr,C.c_size_t],C.c_ssize_t)
done=bind('archive_read_free',[ptr],C.c_int)
class Entry(io.RawIOBase):
 def __init__(self,arc):self.arc=arc
 def readable(self):return True
 def readinto(self,b):
  buf=(C.c_char*len(b)).from_buffer(b)
  n=read(self.arc,buf,len(b))
  if n<0:raise OSError(err(self.arc))
  return n
def rows(file,filename):
 arc=new()
 try:
  supportf(arc);support7z(arc)
  if op(arc,os.fsencode(file),1024*1024):raise OSError(err(arc))
  e=ptr()
  while nxt(arc,C.byref(e))==0:
   if Path(os.fsdecode(epath(e))).name!=filename:continue
   with io.BufferedReader(Entry(arc),buffer_size=256*1024) as f:
    for _,el in etree.iterparse(f,events=('end',),tag='row',resolve_entities=False,no_network=True,huge_tree=False):
     yield dict(el.attrib);el.clear()
     while el.getprevious() is not None:del el.getparent()[0]
   return
  raise ValueError(f'{file}: {filename} absent')
 finally:done(arc)
def prose(s):
 d=html.fragment_fromstring(s,create_parent='div')
 if d.xpath('.//pre|.//code|.//script|.//style'):return None
 for e in d.iter():
  t=e.tag
  if t in {'br','p','li','blockquote','h1','h2','h3','h4','td','th','div','hr'}:
   e.tail='\n\n'+(e.tail or '')
 return re.sub(r'\n\s*\n(?:\s*\n)+','\n\n',d.text_content()).strip()
def sha_file(file):
 with file.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
SEED='Interal_EN_Mixed_1.0/forum/v1'
end_date='2022-11-30'
start_date='2013-01-01'
CAP=670000
AUTHOR_CAP=28000
def main(file):
 host=file.stem+'.stackexchange.com'
 base='https://'+host
 url='https://archive.org/download/stackexchange/'+host+'.7z'
 output=P/f'forum-{file.stem}.jsonl.zst'
 stat=P/f'forum-{file.stem}.json'
 if output.exists() and stat.exists() and json.loads(stat.read_text()).get('algorithm')=='v2':return
 ex=collections.Counter()
 # Parse Users.xml once (published display names only; no unused user data retained).
 users={k:v for r in rows(file,'Users.xml') if (k:=r.get('Id')) and (v:=r.get('DisplayName'))}
 with sqlite3.connect(':memory:') as db:
  db.execute('create table p (id int primary key, q int not null, title text, body text not null, date text not null, ver text not null, owner_id text, owner text, score int not null, rank text)')
  db.execute('create index p_q on p (q,rank)')
  for r in rows(file,'Posts.xml'):
   ty=r.get('PostTypeId');ident=r.get('Id'); root=ident if ty=='1' else r.get('ParentId')
   if ty not in {'1','2'} or not root:ex['not question or answer']+=1;continue
   date=r.get('CreationDate','');edit=r.get('LastEditDate',date)
   if not date or date[:10]<start_date or edit[:10]>=end_date:ex['outside date window; pre-ChatGPT']+=1;continue
   if 'ClosedDate' in r or (score:=int(r.get('Score','0')))<0:ex['closed or negative vote']+=1;continue
   ver=r.get('ContentLicense','').strip()
   if ver not in {'CC BY-SA 2.5','CC BY-SA 3.0','CC BY-SA 4.0'}:ex['no explicit ContentLicense']+=1;continue
   uid=r.get('OwnerUserId');name=users.get(uid) or r.get('OwnerDisplayName')
   if not name:ex['no attributable display name']+=1;continue
   try:t=prose(r.get('Body',''))
   except ValueError:ex['unparseable HTML']+=1;continue
   if not t:ex['empty or code']+=1;continue
   if AI.search(t):ex['explicit machine text or translation marker']+=1;continue
   title=r.get('Title') if ty=='1' else None
   if title and AI.search(title):ex['explicit machine marker in title']+=1;continue
   rank=hashlib.sha256((SEED+'\0'+host+'\0'+ident).encode()).hexdigest()
   db.execute('insert into p values (?,?,?,?,?,?,?,?,?,?)',(ident,root,title,t,date,ver,uid,name,score,rank))
  cnt=0;total=0; seen=set(); aw=collections.Counter()
  tmp=output.with_suffix('.partial')
  with Z.open(tmp,'wb',cctx=Z.ZstdCompressor(level=10,write_checksum=True)) as f:
   q=db.execute('select id,title from p where id=q order by rank')
   for thread,title in q:
    head_accepted=False
    for pid,ptitle,t,date,ver,uid,name in db.execute('select id,title,body,date,ver,owner_id,owner from p where q=? order by id!=q,id',(thread,)):
     if pid!=thread and not head_accepted:ex['parent question not selected']+=1;continue
     if ptitle:t=ptitle+'\n\n'+t
     words=sum(1 for _ in W.finditer(t))
     key=uid or name
     if not 30<=words<=4400 or aw[key]+words>AUTHOR_CAP:ex['post size or author cap']+=1;continue
     h=hashlib.sha256(t.encode()).hexdigest()
     if h in seen:ex['site exact duplicate']+=1;continue
     if total+words>CAP:ex['site word cap']+=1;continue
     d=dict(id=f'se:{host}:{pid}',text=t,source='Stack Exchange / '+host,genre='forum',url=f'{base}/a/{pid}' if thread!=pid else f'{base}/questions/{pid}',date=date[:10],country=None,license=ver,words=words,sha256=h,title=title,author=name,author_url=f'{base}/users/{uid}' if uid else None,thread_id=f'se:{host}:{thread}',parent_url=f'{base}/questions/{thread}',site=host,source_download_url=url)
     f.write((json.dumps(d,ensure_ascii=False,separators=(',',':'))+'\n').encode())
     cnt+=1;total+=words;seen.add(h);aw[key]+=words
     if pid==thread:head_accepted=True
    if CAP-total<30:break
  tmp.rename(output)
  res=dict(algorithm='v2',site=host,docs=cnt,words=total,archive=url,archive_sha256=sha_file(file),artifact_sha256=sha_file(output),artifact_bytes=output.stat().st_size,unique_authors=len(aw),author_word_max=max(aw.values(),default=0),exclusions=ex,provenance='Archive.org Stack Exchange public dump, April 2024; explicit ContentLicense')
  stat.write_text(json.dumps(res,ensure_ascii=False,indent=2)+'\n')
  print(json.dumps(res,ensure_ascii=False),flush=True)
if __name__=='__main__':
 for fn in sys.argv[1:]:
  try:main(Path(fn))
  except Exception as e:print(f'ERROR {fn} {type(e).__name__} {e}',file=sys.stderr,flush=True)
