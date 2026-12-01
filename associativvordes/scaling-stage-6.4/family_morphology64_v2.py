#!/usr/bin/env python3
"""Full GLeMM carrier routing by literal stem or endpoint, never a membership rule."""
import bz2,collections,hashlib,io,json,os,sqlite3,time,unicodedata,zipfile
from pathlib import Path
R=Path(__file__).resolve().parent;O=R/'result';A=R.parent/'GLeMM-2.0-39502017(2).zip';PIN='192fc1cb8b9521f68c57b6b80d4afad50e94fe0847c3da11bab2a7fc1c3ecd40';F=O/'family-routes64-v2.sqlite'
LANG={'deu':'de','eng':'en','esp':'es','fra':'fr','ita':'it','rus':'ru'}
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def nfc(x):return unicodedata.normalize('NFC',x)
def ro(p):return p.resolve().as_uri()+'?mode=ro&immutable=1'
def need(b,m):
 if not b:raise ValueError(m)
def main():
 t=time.monotonic();need(sha(A)==PIN,'source pin');p=O/'family-morphology64-v2.partial';dest=O/'family-morphology64-v2.sqlite';need(not dest.exists(),'immutable result')
 d=sqlite3.connect(p);d.execute('pragma foreign_keys=on');d.execute('pragma synchronous=FULL');d.execute('pragma cache_size=-32768');d.execute('attach database ? as routes',(ro(F),));d.executescript('''create table if not exists source(id text primary key,language text,rows integer,sha256 text,decoded_sha256 text);create table if not exists observation(source text references source(id) deferrable initially deferred,line integer,language text,lemma1 text,pos1 text,lemma2 text,pos2 text,stem text,raw blob,primary key(source,line)) without rowid;create table if not exists route(query text,source text,line integer,field text,channel text,seed_form text,primary key(query,source,line,field,channel,seed_form),foreign key(source,line) references observation(source,line)) without rowid;create table if not exists meta(k text primary key,v text);''')
 identity=canon({'archive':PIN,'routes':sha(F),'code':sha(Path(__file__))});old=d.execute("select v from meta where k='identity'").fetchone();need(old is None or old==(identity,),'checkpoint lock');d.execute('insert or ignore into meta values (?,?)',('identity',identity));d.commit()
 lookup=collections.defaultdict(set)
 for q,ch,l,w,_ in d.execute('select * from routes.seed'):lookup[l,w].add((q,ch,w))
 with zipfile.ZipFile(A) as z:
  entries=sorted(json.loads(z.read('source-lock.json'))['artifacts'],key=lambda x:x['id']);need(len(entries)==12,'source count')
  for e in entries:
   sid=e['id'];l=LANG[e['language']];data=z.read(e['path']);need(len(data)==e['bytes'] and hashlib.sha256(data).hexdigest()==e['sha256'],'source file pin')
   if d.execute('select 1 from source where id=?',(sid,)).fetchone():continue
   with bz2.BZ2File(io.BytesIO(data)) as f,d:
    header=f.readline();h=hashlib.sha256(header);fields=header.rstrip(b'\r\n').split(b'\t');need(fields[:7]==[b'lemma1',b'cat1',b'lemma2',b'cat2',b'stem',b'exponent1',b'exponent2'],'schema');rows=hits=0
    for line,raw in enumerate(f,2):
     h.update(raw);rows+=1;parts=raw.rstrip(b'\r\n').split(b'\t');need(len(parts)==len(fields),'row schema');w,p1,v,p2,s=[nfc(x.decode()) for x in parts[:5]];rr=set()
     for field,term in [('lemma1',w),('lemma2',v),('stem',s)]:
      for key in [('',term),(l,term)]:
       for q,ch,form in lookup.get(key,()):rr.add((q,sid,line,field,ch,form))
     if rr:d.execute('insert into observation values (?,?,?,?,?,?,?,?,?)',(sid,line,l,w,p1,v,p2,s,raw));d.executemany('insert into route values (?,?,?,?,?,?)',sorted(rr));hits+=len(rr)
    d.execute('insert into source values (?,?,?,?,?)',(sid,l,rows,e['sha256'],h.hexdigest()))
   print(sid,rows,hits,flush=True)
 need(d.execute('select count(*),sum(rows) from source').fetchone()==(12,2802615),'source census');need(d.execute('pragma main.integrity_check').fetchone()==('ok',) and not d.execute('pragma main.foreign_key_check').fetchall(),'integrity');need(not d.execute('select query from route except select id from routes.query').fetchone(),'scope')
 # Compare old and enlarged *family-specific carrier* retrieval. No derivative label is a search seed.
 d.execute('attach database ? as cat',(ro(O/'experimental-index.sqlite'),));d.execute('attach database ? as ref',(ro(O/'reopened-reference-evidence.sqlite'),));d.executescript('''create temp table found(query text,language text,word text,channel text,primary key(query,language,word,channel)) without rowid;insert or ignore into found select r.query,c.language,c.word,'graph' from routes.candidate_route r join cat.candidate c on c.id=r.candidate;insert or ignore into found select r.query,a.language,a.word,'dictionary' from routes.dictionary_route r join routes.article a using(edition,line);insert or ignore into found select r.query,a.language,a.lemma1,'glemm' from route r join observation a using(source,line);insert or ignore into found select r.query,a.language,a.lemma2,'glemm' from route r join observation a using(source,line);''')
 import zipfile as zz
 refs={};counts=collections.Counter();bylang=collections.Counter()
 with zz.ZipFile(R.parent/'stage64-eval-b.zip') as z:
  for sp in ('development','internal_validation'):
   for r in z.open(f'projections/{sp}/families.jsonl'):
    x=json.loads(r);refs[x['id']]=x['element_id']
 for sp,fam,l,w in d.execute('select split,family_id,language,word from ref.archive_scope'):
  if fam not in refs:counts[sp,'unregistered_scope']+=1;continue
  channels={x[0] for x in d.execute('select channel from found where query=? and language=? and word=?',(refs[fam],l,w))};state='prior' if channels-{'glemm'} else 'new_glemm' if channels else 'not_found';counts[sp,state]+=1;bylang[l,state]+=1
 countsdb={tab:d.execute('select count(*) from '+tab).fetchone()[0] for tab in ('source','observation','route')};d.commit();d.close();os.replace(p,dest)
 result={'schema':'stage64-family-morphology-routing/2','source_lock':json.loads(identity),'counts':countsdb,'all_source_rows':2802615,'family_scoped_reference_exact_spelling':[list(k)+[v] for k,v in sorted(counts.items())],'by_language':[list(k)+[v] for k,v in sorted(bylang.items())],'scope':'Exact GLeMM stem/endpoint field is only a retrieval cue; GLeMM is not independent proof of a historical branch or canonical lexical identity.','new_canonical_memberships':0,'stage64_complete':False,'production_changed':False,'seconds':time.monotonic()-t,'bytes':dest.stat().st_size,'sha256':sha(dest)};(O/'family-morphology64-v2-receipt.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(canon(result),flush=True)
if __name__=='__main__':main()
