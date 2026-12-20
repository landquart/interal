#!/usr/bin/env python3
"""Document-near-duplicate ledger: language/rule-resolved streams -> exact, then band candidates, exact 5-shingle Jaccard or containment. Checkpoint each input separately. Alpha 5-shingles preserve accents.
Usage: python fr_dedup.py workdir /path/libfrnear.so inputs [--exclude-keys ..., --program ...]."""
import sys,os,ctypes as T,sqlite3,hashlib,io,zstandard as z,json,struct,collections as C,array,traceback
from pathlib import Path
from fr_screen import WORD,AP
def run(work,so,sets,flags):
 work=Path(work);work.mkdir(exist_ok=True,parents=True);db=sqlite3.connect(work/'near.sqlite')
 db.executescript('PRAGMA journal_mode=delete;PRAGMA synchronous=NORMAL;PRAGMA cache_size=-30000;PRAGMA temp_store=MEMORY;CREATE TABLE IF NOT EXISTS us(n INTEGER PRIMARY KEY,dataset TEXT,seq INTEGER,id TEXT UNIQUE,norm TEXT UNIQUE, hash TEXT, source TEXT,orig TEXT,words INT,off INT,len INT,sketch BLOB);CREATE TABLE IF NOT EXISTS rejects(dataset TEXT,seq INTEGER,id TEXT,words INT,source TEXT,reason TEXT,kept TEXT,score REAL,contain REAL);CREATE TABLE IF NOT EXISTS partial(dataset TEXT PRIMARY KEY, sha TEXT, rows INT, accepted INT, words INT, offset INT);CREATE TABLE IF NOT EXISTS ck(dataset TEXT PRIMARY KEY, sha TEXT, rows INT, accepted INT, words INT, offset INT);')
 excluded=set()
 for x in flags:
  if x:
   for row in open(x):
    d=json.loads(row);excluded.add((d['source'],str(d['original_id'])))
 L=T.CDLL(so);U=T.c_uint64;I=T.c_int;P=T.c_void_p;S=T.c_char_p
 L.index_init.restype=P;L.sketch.argtypes=[S,T.POINTER(U)];L.candidates.argtypes=[P,T.POINTER(U),I,T.POINTER(I),I];L.candidates.restype=I;L.similar.argtypes=[S,S,T.POINTER(T.c_double)];L.add.argtypes=[P,T.POINTER(U),I,I];L.overflow.argtypes=[P];L.overflow.restype=U
 index=L.index_init(); sk=(U*20)();out=(I*5000)();scores=(T.c_double*2)(); offsets=array.array('Q');lengths=array.array('I')
 # Optional cached word stream enables faithful Jaccard verification instead of treating fingerprint similarity as evidence.
 cache=open(work/'norms.zstd-frames','a+b',buffering=0);last=db.execute('SELECT COALESCE(max(offset),0) FROM (SELECT offset FROM ck UNION ALL SELECT offset FROM partial)').fetchone()[0];cache.truncate(last);cache.seek(0,2);c=z.ZstdCompressor(level=1);dec=z.ZstdDecompressor()
 for n,w,off,length,bits in db.execute('SELECT n,words,off,len,sketch FROM us ORDER BY n'):
  if n!=len(offsets):raise ValueError('bad checkpoint')
  offsets.append(off);lengths.append(length)
  if bits:L.add(index,(U*20).from_buffer_copy(bits),n,w)
 checked=0;N0=len(offsets)
 for tag,folder in sets:
  folder=Path(folder);source=folder/'clean.zst';cat=sqlite3.connect('file:'+str(folder/'catalog.sqlite')+'?mode=ro',uri=True);sig=hashlib.file_digest(open(source,'rb'),'sha256').hexdigest()
  old=db.execute('SELECT sha FROM ck WHERE dataset=?',(tag,)).fetchone()
  if old:
   if sig!=old[0]:raise ValueError('input changed: '+tag)
   continue
  conflict={(s,str(o)) for s,o in cat.execute('SELECT DISTINCT d.source,d.orig FROM d JOIN (SELECT id FROM d GROUP BY id HAVING count(DISTINCT norm)>1) c ON d.id=c.id')}
  pc=db.execute('SELECT sha,rows,accepted,words FROM partial WHERE dataset=?',(tag,)).fetchone();resume=pc[1] if pc else 0
  if pc and sig!=pc[0]:raise ValueError('input changed midstream')
  query=cat.execute('SELECT seq,id,norm,hash FROM d ORDER BY seq');r=0;ok=pc[2] if pc else 0;words=pc[3] if pc else 0;tot=C.Counter();stats=C.Counter()
  with open(source,'rb') as fi,z.ZstdDecompressor().stream_reader(fi) as rr:
   for line,meta in zip(io.TextIOWrapper(rr,encoding='utf8'),query,strict=True):
    r+=1
    if r<=resume:continue
    d=json.loads(line);seq,doc,nh,hh=meta;w=d['words'];src=d['source'];reason=kept=None;jv=cv=0.
    if d['id']!=doc or seq!=r-1:raise ValueError('mismatched stream/catalog')
    if (src,str(d.get('original_id'))) in excluded:reason='external_source_reuse'
    elif (src,str(d.get('original_id'))) in conflict:reason='ambiguous_input_article_revision'
    elif src=='cefc/frenchoralnarrative':reason='conflicting_original_ND_rights'
    elif src.startswith('cefc/') and d['genre']=='speech' and not d.get('year'):reason='missing_speech_recording_year_pending_provenance'
    else:
     cur=db.execute('SELECT id,norm,hash FROM us WHERE id=?',(doc,)).fetchone()
     if cur:
      reason='same_id_different_text' if cur[1]!=nh else 'same_id_duplicate';kept=cur[0]
     else:
      cur=db.execute('SELECT id,hash FROM us WHERE norm=?',(nh,)).fetchone()
      if cur:kept,kh=cur;reason=('identical_text' if kh==hh else 'normalized_duplicate')
    if reason is None:
     # Casefold entire text, then normalize alpha words incl source-preserved joiner characters.
     ns=' '.join(WORD.findall(d['text'].casefold().translate(AP))).encode()
     if w>=20:
      L.sketch(ns,sk);count=L.candidates(index,sk,w,out,5000)
      for prev in sorted(out[:count]):
       other=dec.decompress(os.pread(cache.fileno(),lengths[prev],offsets[prev]));L.similar(ns,other,scores);checked+=1
       jv,cv=scores
       if jv>=(.80 if w>=40 else .90) or (w>=40 and cv>=.93):
        reason='near_duplicate';kept=db.execute('SELECT id FROM us WHERE n=?',(prev,)).fetchone()[0];break
     if reason is None:
      n=len(offsets);off=cache.tell();bin=c.compress(ns) if w>=20 else b'';cache.write(bin);ln=len(bin);offsets.append(off);lengths.append(ln)
      bits=bytes(sk) if w>=20 else None
      db.execute('INSERT INTO us VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',(n,tag,seq,doc,nh,hh,src,d.get('original_id'),w,off,ln,bits));ok+=1;words+=w
      if w>=20:L.add(index,sk,n,w)
    if reason:
     stats[reason]+=1;db.execute('INSERT INTO rejects VALUES(?,?,?,?,?,?,?,?,?)',(tag,seq,doc,w,src,reason,kept,jv if reason=='near_duplicate' else None,cv if reason=='near_duplicate' else None))
    if r%20000==0:
     db.execute('INSERT OR REPLACE INTO partial VALUES(?,?,?,?,?,?)',(tag,sig,r,ok,words,cache.tell()));db.commit()
    if r%50000==0:print(tag,r,ok,words,dict(stats),flush=True)
  db.execute('DELETE FROM partial WHERE dataset=?',(tag,));db.execute('INSERT INTO ck VALUES(?,?,?,?,?,?)',(tag,sig,r,ok,words,cache.tell()));db.commit();print('CHECKPOINT',tag,r,ok,words,stats,flush=True)
 stats={'inputs':list(db.execute('SELECT * FROM ck ORDER BY dataset')),'total_new_accepted':len(offsets)-N0,'confirmed_used_exact_shingle_evaluations_this_run':checked,'candidate_buckets_saturated_this_run':L.overflow(index),'rejects':list(db.execute('SELECT reason,count(*),sum(words) FROM rejects GROUP BY reason'))}
 (work/'dedup-statistics.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2));db.close();cache.close();print('DONE',stats,flush=True)
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('work');p.add_argument('so');p.add_argument('--input',nargs=2,action='append',required=True);p.add_argument('--flags',action='append',default=[])
 args=p.parse_args();run(args.work,args.so,args.input,args.flags)

