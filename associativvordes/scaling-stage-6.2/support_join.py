#!/usr/bin/env python3
"""Locked source-record joins for the nested historical/typed hypothesis sample.
Native identities, dictionary reading slots and spelling observations remain distinct.
"""
import argparse,bz2,collections,csv,gzip,hashlib,io,json,os,resource,sqlite3,sys,time,unicodedata,zipfile
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from native_compact import sha,check,canon,ro
RU=dict(zip('абвгдежзийклмнопрстуфхцчшыэ','abvgdežzijklmnoprstufxcčšyè')); RU.update({'ё':'jo','щ':'šč','ю':'ju','я':'ja','ь':'ĭ','ъ':'ŭ'})
LANG={'deu':'de','eng':'en','esp':'es','fra':'fr','ita':'it','rus':'ru'}
PINS={'ru':'98bebfb8013064d23bc6f0981b64cd097f64e098c9e434ebb97684c9606cc2da','de':'3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe','ru_index':'cc4f4370ecf384296c8af49800f184cba7fd0eb01eb601245847e3248894188b','de_index':'fdccc66b57f9c5b043ec0e1c44fca11028b11fed46b841403bc016466a197443','glemm':'192fc1cb8b9521f68c57b6b80d4afad50e94fe0847c3da11bab2a7fc1c3ecd40','vasmer':'1ed5e4c0232d2370597a793cd6f763acd50846d132aecc3058349ba460f127e7'}
def nfc(w):return unicodedata.normalize('NFC',w)
def project(w):return ''.join(RU.get(c,c) for c in w) if w and all(c in RU or c in '- ' for c in w) else None
def make_candidates(native,typed,out):
 check(not out.exists(),'fresh candidates');d=sqlite3.connect(out);d.executescript('''create table candidate(id text primary key,unit text,source_id text,language text,word text,gloss text,channel text);create table meta(key text primary key,value text);''')
 with ro(native) as n,ro(typed) as t,d:
  d.executemany('insert into candidate values (?,?,?,?,?,?,?)',((f'E:{a}:{i}',f'E:{a}',i,l,w,g,'etymdb') for a,i,l,w,g,_ in n.execute('select * from candidate order by anchor,native_id')))
  for se,sl,ed,line,l,w,p,raw in t.execute('select distinct seed_edition,seed_line,a.edition,a.line,language,word,pos,payload from link l join article a on (a.edition,a.line)=(l.edition,l.line) order by seed_edition,seed_line,a.edition,a.line'):
   x=json.loads(raw);d.execute('insert into candidate values (?,?,?,?,?,?,?)',(f'W:{se}:{sl}:{ed}:{line}',f'W:{se}:{sl}',f'{ed}:{line}',l,w,canon([r.get('glosses',[]) for r in x.get('senses',[])]),'typed_source_article'))
  d.executemany('insert into meta values (?,?)',[('native',sha(native)),('typed',sha(typed))])
 count=d.execute('select count(*) from candidate').fetchone()[0];d.close();return count

def lookup(candidates):
 d=ro(candidates);m=collections.defaultdict(list);p=collections.defaultdict(list)
 for i,l,w,c in d.execute('select id,language,word,channel from candidate order by id'):
  m[l,nfc(w)].append(i)
  if l=='ru' and c=='etymdb':p[nfc(w)].append(i)
 d.close();return m,p

def matches(m,p,l,w):
 result=[(i,'exact') for i in m.get((l,w),())]
 if l=='ru' and (key:=project(w)) is not None:result.extend((i,'etymdb_source_transliteration') for i in p.get(key,()))
 return result

def finish(d,tmp,dest,identity,start,extra):
 check(d.execute('pragma integrity_check').fetchall()==[('ok',)] and not d.execute('pragma foreign_key_check').fetchall(),'integrity');counts={k:d.execute('select count(*) from '+k).fetchone()[0] for k, in d.execute("select name from sqlite_master where type='table'")};d.close();r={'identity':identity,'counts':counts,'seconds':time.monotonic()-start,'peakRSSKiB':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'sha256':sha(tmp),'bytes':tmp.stat().st_size,**extra};rr=dest.with_suffix('.json');rr.write_text(canon(r)+'\n');os.replace(tmp,dest);return r

def begin(candidates,out,name,identity):
 dest=out/(name+'.sqlite');tmp=dest.with_suffix('.partial');identity.update({'candidateSHA256':sha(candidates),'codeSHA256':sha(Path(__file__))})
 if dest.exists():
  r=json.loads(dest.with_suffix('.json').read_text());check(r['identity']==identity and sha(dest)==r['sha256'],'cache mismatch');return dest,tmp,r
 check(not tmp.exists(),'unfinished source join; retain and rebuild separately');return dest,tmp,None

def wiki(job):
 ed,candidates,archive,index,out=map(str,job);candidates,archive,index,out=map(Path,(candidates,archive,index,out));t=time.monotonic();check(sha(archive)==PINS[ed] and sha(index)==PINS[ed+'_index'],'wiki input');ident={'edition':ed,'archive':PINS[ed],'index':PINS[ed+'_index']};dest,tmp,r=begin(candidates,out,'wiki-'+ed,ident)
 if r:return {**r,'cacheHit':True,'replaySeconds':time.monotonic()-t}
 m,p=lookup(candidates);idx=ro(index);selected=collections.defaultdict(set);d=sqlite3.connect(tmp);d.execute('pragma foreign_keys=on');d.execute('pragma cache_size=-32768');d.executescript('''create table article(line integer primary key,offset integer,length integer,language text,word text,pos text,sense_slots integer,raw_sha256 text,payload blob);create table reading(line integer references article(line),slot integer,glosses text,payload text,primary key(line,slot)) without rowid;create table link(candidate text,line integer references article(line),channel text,primary key(candidate,line,channel)) without rowid;''')
 # Indexed exact lookups + one scan only for the documented Russian projection.
 start=time.monotonic();meta={}
 for (l,w),ids in m.items():
  for row in idx.execute('select line,offset,length,language,word,pos,sense_slots,raw_sha256 from record where language=? and word=?',(l,w)):
   meta[row[0]]=row;selected[row[0]].update((i,'exact') for i in ids)
 for row in idx.execute("select line,offset,length,language,word,pos,sense_slots,raw_sha256 from record where language='ru'"):
  key=project(row[4]);ids=p.get(key,()) if key is not None else ()
  if ids:meta[row[0]]=row;selected[row[0]].update((i,'etymdb_source_transliteration') for i in ids)
 indexseconds=time.monotonic()-start
 # Independent scan of all index records: ensures index optimization lost nothing.
 start=time.monotonic();oracle=collections.defaultdict(set)
 for ln,l,w in idx.execute('select line,language,word from record'):
  hit=matches(m,p,l,w)
  if hit:oracle[ln].update(hit)
 check(oracle==selected,'indexed vs full scan');oracleseconds=time.monotonic()-start;idx.close()
 # Stream exact matched source bytes in ascending offsets, avoiding JSON decode of unmatched records.
 start=time.monotonic()
 with gzip.open(archive,'rb') as f,d:
  for ln in sorted(meta):
   row=meta[ln];f.seek(row[1]);raw=f.read(row[2]);check(hashlib.sha256(raw).hexdigest()==row[7],'raw article');x=json.loads(raw);check((x['lang_code'],nfc(x['word']),x.get('pos'),len(x.get('senses',[])))==row[3:7],'source article identity');d.execute('insert into article values (?,?,?,?,?,?,?,?,?)',(*row,raw));d.executemany('insert into reading values (?,?,?,?)',((ln,i,canon(s.get('glosses',[])),canon(s)) for i,s in enumerate(x.get('senses',[]))));d.executemany('insert into link values (?,?,?)',((i,ln,ch) for i,ch in sorted(selected[ln])))
 return finish(d,tmp,dest,ident,t,{'indexedSeconds':indexseconds,'scanOracleSeconds':oracleseconds,'rawReadSeconds':time.monotonic()-start,'oracleEqual':True})

def glemm(job):
 candidates,archive,out=map(Path,job);t=time.monotonic();check(sha(archive)==PINS['glemm'],'glemm pin');ident={'archive':PINS['glemm']};dest,tmp,r=begin(candidates,out,'glemm',ident)
 if r:return {**r,'cacheHit':True,'replaySeconds':time.monotonic()-t}
 m,p=lookup(candidates);d=sqlite3.connect(tmp);d.execute('pragma foreign_keys=on');d.execute('pragma cache_size=-32768');d.executescript('''create table source(id text primary key,language text,rows integer,sha256 text,decoded_sha256 text);create table observation(source_id text,line integer,language text,lemma1 text,pos1 text,lemma2 text,pos2 text,raw blob,primary key(source_id,line)) without rowid;create table link(candidate text,source_id text,line integer,endpoint integer,channel text,primary key(candidate,source_id,line,endpoint,channel),foreign key(source_id,line) references observation(source_id,line)) without rowid;''')
 with zipfile.ZipFile(archive) as z:
  entries=sorted(json.loads(z.read('source-lock.json'))['artifacts'],key=lambda x:x['id']);check(len(entries)==12,'sources')
  for e in entries:
   sid=e['id'];l=LANG[e['language']];data=z.read(e['path']);check(len(data)==e['bytes'] and hashlib.sha256(data).hexdigest()==e['sha256'],'source hash')
   with bz2.BZ2File(io.BytesIO(data)) as f,d:
    header=f.readline();h=hashlib.sha256(header);fields=header.rstrip(b'\r\n').split(b'\t');check(fields[:7]==[b'lemma1',b'cat1',b'lemma2',b'cat2',b'stem',b'exponent1',b'exponent2'],'header');rows=0
    for ln,raw in enumerate(f,2):
     h.update(raw);rows+=1;parts=raw.rstrip(b'\r\n').split(b'\t');check(len(parts)==len(fields),'fields');w,p1,v,p2=[nfc(x.decode('utf-8')) for x in parts[:4]];a=matches(m,p,l,w);b=matches(m,p,l,v)
     if a or b:d.execute('insert into observation values(?,?,?,?,?,?,?,?)',(sid,ln,l,w,p1,v,p2,raw));d.executemany('insert into link values(?,?,?,?,?)',[(i,sid,ln,1,ch) for i,ch in a]+[(i,sid,ln,2,ch) for i,ch in b])
    d.execute('insert into source values(?,?,?,?,?)',(sid,l,rows,e['sha256'],h.hexdigest()))
 check(d.execute('select sum(rows) from source').fetchone()[0]==2802615,'GLeMM count');return finish(d,tmp,dest,ident,t,{'sourceRows':2802615})

def vasmer(job):
 candidates,archive,out=map(Path,job);t=time.monotonic();check(sha(archive)==PINS['vasmer'],'vasmer pin');ident={'archive':PINS['vasmer']};dest,tmp,r=begin(candidates,out,'vasmer',ident)
 if r:return {**r,'cacheHit':True,'replaySeconds':time.monotonic()-t}
 m,p=lookup(candidates);d=sqlite3.connect(tmp);d.execute('pragma foreign_keys=on');d.executescript('''create table article(number integer primary key,line_end integer,word text,payload text);create table link(candidate text,article integer references article(number),channel text,primary key(candidate,article,channel)) without rowid;''');n=0
 with archive.open(encoding='utf-8',newline='') as f,d:
  reader=csv.DictReader(f,delimiter='\t');check({'word','forms','general','origin','trubachev','editorial','pages'}<=set(reader.fieldnames),'Vasmer header')
  for n,row in enumerate(reader,2):
   check(None not in row and all(x is not None for x in row.values()),'Vasmer row');w=nfc(row['word']);hits=matches(m,p,'ru',w)
   if hits:d.execute('insert into article values (?,?,?,?)',(n,reader.line_num,w,canon(row)));d.executemany('insert into link values (?,?,?)',((i,n,ch) for i,ch in hits))
 check(n-1==18279,'Vasmer rows');return finish(d,tmp,dest,ident,t,{'sourceRows':n-1})

def jobrun(x):return {'wiki':wiki,'glemm':glemm,'vasmer':vasmer}[x[0]](x[1])
if __name__=='__main__':
 p=argparse.ArgumentParser();[p.add_argument(x,type=Path) for x in ('native','typed','ru','ru_index','de','de_index','glemm','vasmer','out')];p.add_argument('--workers',type=int,default=3);a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True);c=a.out/'candidates.sqlite';start=time.monotonic()
 if not c.exists():make_candidates(a.native,a.typed,c)
 else:
  with ro(c) as d:check(dict(d.execute('select * from meta'))=={'native':sha(a.native),'typed':sha(a.typed)},'candidate input changed')
 jobs=[('wiki',(ed,c,archive,idx,a.out)) for ed,archive,idx in [('ru',a.ru,a.ru_index),('de',a.de,a.de_index)]]+[('glemm',(c,a.glemm,a.out)),('vasmer',(c,a.vasmer,a.out))]
 if a.workers==1:rs=list(map(jobrun,jobs))
 else:
  with ProcessPoolExecutor(max_workers=a.workers) as pool:rs=list(pool.map(jobrun,jobs))
 r={'schema':'stage62-source-support/1','workers':a.workers,'candidateSHA256':sha(c),'sources':rs,'seconds':time.monotonic()-start};(a.out/'report.json').write_text(canon(r)+'\n');print(canon(r),flush=True)
