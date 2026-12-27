"""BLIND discovery. This module has NO database, reference-family list, or family IDs as inputs.
Take all upstream full-run R22 named routes + all actual lexical reverse-pertainyms in pinned WordNet3.
The latter only proposes a documentable candidate route, never an associative member or proof of its spelling.
"""
import json,gzip,zipfile,hashlib,sys,pathlib,time
def sha(f):return hashlib.file_digest(open(f,'rb'),'sha256').hexdigest()
def build(r22,wn,et,output):
 start=time.monotonic();assert sha(wn)=='cbda5ea6eef7f36a97a43d4a75f85e07fccbb4f23657d27b4ccbc93e2646ab59' and sha(et)=='cad152fb7d903d2b23a3c462416d7a5177ca1aa337c5f4725bf4ca0538829f54'
 raw=json.loads(gzip.decompress(pathlib.Path(r22).read_bytes()));rr=raw['rows'];assert len(rr)==6408
 wanted={i for row in rr for q in row['checked_l'].values() for i in q['source_form_term_ids']};names={}
 for line in open(et):
  a=line.rstrip('\n').split('\t',4)
  if len(a)>3 and int(a[0]) in wanted:names[int(a[0])]=a[1],a[3].strip()
 named=[]
 for row in rr:
  evidence=sorted({(l,names[i][1]) for l,q in row['checked_l'].items() for i in q['source_form_term_ids'] if i in names and names[i][0]==l})
  named.append([row['target'],row['origin_id'],row['origin_language'],row['origin_form'],evidence])
 z=zipfile.ZipFile(wn);nouns={}
 for b in z.read('wordnet/data.noun').splitlines():
  if b[:8].isdigit():
   a=b.split(b'|')[0].decode().split();nouns[a[0]]=[a[4+2*i].replace('_',' ') for i in range(int(a[3],16))]
 reverse=[]
 for b in z.read('wordnet/data.adj').splitlines():
  if not b[:8].isdigit():continue
  a=b.split(b'|')[0].decode().split();n=int(a[3],16);k=4+2*n;ws=[a[4+i*2].replace('_',' ') for i in range(n)]
  for i in range(int(a[k])):
   p,off,pn,pair=a[k+1+4*i:k+5+4*i]
   if p!='\\' or pn!='n' or pair=='0000':continue
   j,v=int(pair[:2],16)-1,int(pair[2:],16)-1
   if not(0<=j<n and 0<=v<len(nouns.get(off,[]))):continue
   reverse.append([off+'-n',a[0]+'-a',ws[j],nouns[off][v],j+1,v+1])
 out=dict(named=sorted(named),reverse=sorted(set(tuple(x) for x in reverse)));packed=gzip.compress(json.dumps(out,ensure_ascii=False,separators=(',',':'),sort_keys=True).encode(),mtime=0);pathlib.Path(output).write_bytes(packed);print(len(named),len(reverse),len({x[0] for x in reverse}),len(set(x[0] for x in reverse)-set(x[0] for x in named)),round(time.monotonic()-start,3),hashlib.sha256(packed).hexdigest())
if __name__=='__main__':build(*sys.argv[1:])
