"""Recreate original block addresses without exposing document identifiers or text. Python 3.11+, zstandard."""
import argparse,hashlib,io,json
from pathlib import Path
import zstandard as z
C03='3d337327b102d4bba3e5b3940faf41052f790ba1c617159adfcffd3d0f1bffe0'
SEALED='a3eb010a995809512662c7afc0c47b8c30f28638d29dc864a913a5acc8acbbb4'
MASKED_ORDINAL_WORDS={221409:389,221445:215,230741:482}
def run(src,dest):
 with src.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==C03,'use unmodified C03 parent'
 dest.mkdir(parents=True,exist_ok=True);out=dest/'block-plan-C03.jsonl';tmp=out.with_suffix('.partial');start=ct=words=n=b=total=0;seen=set()
 with src.open('rb') as f,z.ZstdDecompressor().stream_reader(f) as zr,tmp.open('w') as w:
  def append(i):w.write(json.dumps({'block':b,'records':ct,'source_words':words,'start_row':start,'last_row':i})+'\n')
  for i,line in enumerate(io.TextIOWrapper(zr,encoding='utf-8')):
   t=json.loads(line)['words'];total+=t;ct+=1;words+=t;n+=1
   if i in MASKED_ORDINAL_WORDS:assert t==MASKED_ORDINAL_WORDS[i];seen.add(i)
   if ct>=300 or words>=45000:append(i);b+=1;start=i+1;ct=words=0
  if ct:append(n-1);b+=1
 assert b==1425 and n==233466 and total==46125253 and seen==MASKED_ORDINAL_WORDS.keys()
 assert n-len(seen)==233463 and total-sum(MASKED_ORDINAL_WORDS.values())==46124167
 tmp.replace(out)
 print('blocks',b,'parent docs',n,'sealed docs',n-len(seen),'sealed surface words',total-sum(MASKED_ORDINAL_WORDS.values()))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('parent',type=Path);p.add_argument('dest',type=Path);a=p.parse_args();run(a.parent,a.dest)
