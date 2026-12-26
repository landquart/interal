"""Read-only source-address dispatch; never infers a model or membership."""
import argparse,sqlite3,json,zlib,hashlib,struct,time
from pathlib import Path
LANGS=('en','de','fr','es','it','ru')
BASE='b3dda52e13ca7078bfc768c4e3ed95c4d182ac5ba4bd7e2c7a8890b3b50e356a'
def sha(p):return hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
def ro(p):return sqlite3.connect(Path(p).resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def candidate(db,f,l,target,offset=0,limit=10):
 if l not in LANGS or not target.strip() or offset<0 or not 1<=limit<=50:raise ValueError('lang/target/page')
 d=ro(db);sh=d.execute('select sh from rg_family where id=?',(f,)).fetchone()
 if not sh:return {'family':f,'target':target,'known_family':False,'total':0,'rows':[]}
 sh=sh[0];n,git,ids,g=d.execute('select n,git,word_ids,groups from rg_memberblock where lang=? and sh=?',(l,sh)).fetchone()
 g=json.loads(zlib.decompress(g)); bounds=[(start,g[i+1][0] if i+1<len(g) else n) for i,(start,fam) in enumerate(g) if fam==f]
 assert len(bounds)<=1
 lo,hi=bounds[0] if bounds else (0,0);ids=zlib.decompress(ids);rows=[];cache={}
 for j in range(lo+min(hi-lo,offset),lo+min(hi-lo,offset+limit)):
  wid=struct.unpack_from('<I',ids,j*4)[0];w=d.execute('select w from rg_word_'+l+' where id=?',(wid,)).fetchone()[0];refs=[]
  for ln,pos,et,blk,idx in d.execute('select line,pos,etno,blk,idx from rg_article_'+l+' where w=? order by line',(w,)):
   if blk not in cache:cache[blk]=json.loads(zlib.decompress(d.execute('select b from rg_block_'+l+' where id=?',(blk,)).fetchone()[0]))
   for slot,sid,*_ in cache[blk][idx][0]:refs.append([f'k:{l}:{ln}:{slot}',sid,pos,et])
  wn=list(d.execute('select src,sense,synset,pos from rg_wn where l=? and w=? order by 1,2,3,4',(l,w)))
  rows.append(dict(word=w,route=[git,sh,j],source_readings=refs,wordnet=wn,counts_as_confirmed=False,status='candidate_readings_unassigned_to_target' if refs or wn else 'no_reading_in_checked_sources'))
 return dict(family=f,lang=l,target=target,known_family=True,total=hi-lo,next_offset=offset+limit if offset+limit<hi-lo else None,rows=rows,action='admit_search_only')
