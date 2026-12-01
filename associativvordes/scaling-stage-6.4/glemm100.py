import bz2,collections,hashlib,io,json,os,resource,sqlite3,sys,time,unicodedata,zipfile
from pathlib import Path
PIN='192fc1cb8b9521f68c57b6b80d4afad50e94fe0847c3da11bab2a7fc1c3ecd40'
RU=dict(zip('абвгдежзийклмнопрстуфхцчшыэ','abvgdežzijklmnoprstufxcčšyè')); RU.update({'ё':'jo','щ':'šč','ю':'ju','я':'ja','ь':'ĭ','ъ':'ŭ'})
LANG={'deu':'de','eng':'en','esp':'es','fra':'fr','ita':'it','rus':'ru'}
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def nfc(w):return unicodedata.normalize('NFC',w)
def project(w):return ''.join(RU.get(c,c) for c in w) if w and all(c in RU or c in '- ' for c in w) else None
def main(root,archive):
 t=time.monotonic();assert sha(archive)==PIN
 c=root/'support100/candidates.sqlite';dest=root/'support100/glemm.sqlite';tmp=dest.with_suffix('.partial');assert not dest.exists()
 m=collections.defaultdict(list);p=collections.defaultdict(list)
 with sqlite3.connect(c) as d:
  for i,l,w,ch in d.execute('select id,language,word,channel from candidate order by id'):
   m[l,nfc(w)].append(i)
   if l=='ru' and ch=='etymdb':p[nfc(w)].append(i)
 def matches(l,w):
  a=[(i,'exact') for i in m.get((l,w),())]
  if l=='ru' and (key:=project(w)) is not None:a.extend((i,'etymdb_source_transliteration') for i in p.get(key,()))
  return a
 d=sqlite3.connect(tmp);d.execute('pragma foreign_keys=on');d.execute('pragma cache_size=-32768');d.execute('pragma synchronous=FULL');d.executescript('''create table if not exists source(id text primary key,language text,rows integer,sha256 text,decoded_sha256 text);create table if not exists observation(source_id text,line integer,language text,lemma1 text,pos1 text,lemma2 text,pos2 text,raw blob,primary key(source_id,line)) without rowid;create table if not exists link(candidate text,source_id text,line integer,endpoint integer,channel text,primary key(candidate,source_id,line,endpoint,channel),foreign key(source_id,line) references observation(source_id,line)) without rowid;''')
 sources=[]
 with zipfile.ZipFile(archive) as z:
  entries=sorted(json.loads(z.read('source-lock.json'))['artifacts'],key=lambda x:x['id']);assert len(entries)==12
  for e in entries:
   sid=e['id'];l=LANG[e['language']];data=z.read(e['path']);assert len(data)==e['bytes'] and hashlib.sha256(data).hexdigest()==e['sha256'];nobs=nlinks=0
   prior=d.execute("select rows,sha256,decoded_sha256 from source where id=?",(sid,)).fetchone()
   if prior:
    assert prior[1]==e["sha256"]
    nobs=d.execute("select count(*) from observation where source_id=?",(sid,)).fetchone()[0];nlinks=d.execute("select count(*) from link where source_id=?",(sid,)).fetchone()[0]
    sources.append({"source":sid,"language":l,"rows":prior[0],"observations":nobs,"links":nlinks,"sha256":prior[1],"decoded_sha256":prior[2]});continue
   with bz2.BZ2File(io.BytesIO(data)) as f,d:
    header=f.readline();h=hashlib.sha256(header);fields=header.rstrip(b'\r\n').split(b'\t');assert fields[:7]==[b'lemma1',b'cat1',b'lemma2',b'cat2',b'stem',b'exponent1',b'exponent2'];rows=0
    for ln,raw in enumerate(f,2):
     h.update(raw);rows+=1;parts=raw.rstrip(b'\r\n').split(b'\t');assert len(parts)==len(fields);w,p1,v,p2=[nfc(x.decode('utf-8')) for x in parts[:4]];a=matches(l,w);b=matches(l,v)
     if a or b:
      d.execute('insert into observation values(?,?,?,?,?,?,?,?)',(sid,ln,l,w,p1,v,p2,raw));d.executemany('insert into link values(?,?,?,?,?)',[(i,sid,ln,1,ch) for i,ch in a]+[(i,sid,ln,2,ch) for i,ch in b]);nobs+=1;nlinks+=len(a)+len(b)
    d.execute('insert into source values(?,?,?,?,?)',(sid,l,rows,e['sha256'],h.hexdigest()))
   sources.append({'source':sid,'language':l,'rows':rows,'observations':nobs,'links':nlinks,'sha256':e['sha256'],'decoded_sha256':h.hexdigest()});print(sources[-1],flush=True)
 assert d.execute('select sum(rows) from source').fetchone()[0]==2802615
 assert d.execute('pragma integrity_check').fetchone()==('ok',) and not d.execute('pragma foreign_key_check').fetchall()
 d.execute('attach database ? as c',(str(c),));assert not d.execute('select candidate from link except select id from c.candidate').fetchone()
 counts={k:d.execute('select count(*) from '+k).fetchone()[0] for k in ('source','observation','link')}
 d.execute('attach database ? as f',(str(root/'frame.sqlite'),));d.execute('create temp table old_unit(id text primary key)');d.execute("insert into old_unit select 'E:'||id from f.historical_anchor order by priority,id limit 54905")
 for ed,stratum,n in d.execute('select edition,stratum,count(*) from f.element group by edition,stratum').fetchall():
  d.execute("insert into old_unit select 'W:'||edition||':'||line from f.element where edition=? and stratum=? order by priority,line limit ?",(ed,stratum,(n*25+99)//100))
 old=d.execute('select count(*) from old_unit').fetchone()[0];assert old==58496,old
 n=d.execute('select count(*) from c.candidate join old_unit on unit=old_unit.id').fetchone()[0];assert n==223448,n
 prior=d.execute('select count(*) from link l join c.candidate c on c.id=l.candidate join old_unit o on c.unit=o.id').fetchone()[0];assert prior==2987950,prior
 obs=d.execute('select count(*) from (select distinct l.source_id,l.line from link l join c.candidate c on c.id=l.candidate join old_unit o on c.unit=o.id)').fetchone()[0];assert obs==774450,obs
 d.create_function('nfc',1,nfc,deterministic=True);d.create_function('project',1,project,deterministic=True)
 bad=d.execute('''select 1 from link l join observation o using(source_id,line) join c.candidate c on c.id=l.candidate where c.language<>o.language or (case l.channel when 'exact' then nfc(c.word) is not nfc(case l.endpoint when 1 then o.lemma1 else o.lemma2 end) when 'etymdb_source_transliteration' then c.language<>'ru' or c.channel<>'etymdb' or nfc(c.word) is not project(case l.endpoint when 1 then o.lemma1 else o.lemma2 end) else 1 end) limit 1''').fetchone();assert not bad
 bylang=d.execute('select o.language,count(*),count(distinct l.candidate) from link l join observation o using(source_id,line) group by o.language order by o.language').fetchall()
 d.close();os.replace(tmp,dest)
 result={'schema':'stage64-glemm-replay/1','source_archive_sha256':PIN,'candidate_sha256':sha(c),'database_sha256':sha(dest),'counts':counts,'source_rows':2802615,'prior_25pct':{'units':old,'candidates':n,'links':prior,'observations':obs},'by_language':bylang,'all_links_endpoint_checked':True,'sources':sources,'bytes':dest.stat().st_size,'wall_seconds':time.monotonic()-t,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
 (root/'glemm-receipt.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False),flush=True)
if __name__=='__main__':main(*map(Path,sys.argv[1:3]))
