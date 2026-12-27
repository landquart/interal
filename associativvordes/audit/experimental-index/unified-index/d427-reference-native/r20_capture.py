"""Verify receipts against content-addressed Git search blocks and pinned national sources. Missing technical address is distinct from lexical membership."""
import json,sys,pathlib,hashlib
from r20_native import R,H
from r18_public_native_screen import LANG,sha,PINS
def capture(inp,out):
 records={};mapping=json.load(open(inp))
 for l,base,w,pos,af,line,gloss,u,v in R:
  rid=l+':'+w.lower();hit=mapping[rid];assert len(hit)<=1
  a=hit[0] if hit else dict(language=l,word=w.lower(),ordinal=None,path=None,git_blob=None,positive_ipm=[])
  if hit:
   b=(H/'search-cache'/a['path'].replace('/','_')).read_bytes();assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==a['git_blob']
   data=json.loads(b);assert data['entries'][a['ordinal']-data['first_id']][0]==w.lower()
  if line:
   filename=LANG[l]+'.derivational.v1.tsv';assert sha(H/filename)==PINS[filename]
   b=(H/filename).read_bytes().splitlines()[line-1];col=b.decode().split('\t');assert col[:2]==[base,w] and col[4]==af.strip('-') and col[5]=='prefix'
   a['morphynet_line_sha256']=hashlib.sha256(b).hexdigest();a['morphynet_source_sha256']=PINS[filename]
  a['source_row']=line;records[rid]=a
 pathlib.Path(out).write_text(json.dumps(records,ensure_ascii=False,sort_keys=True,indent=1)+'\n')
if __name__=='__main__':capture(*sys.argv[1:])
