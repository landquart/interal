"""Blind independent retrieval of adjectival TARGET senses. Predicates are NOT primary-word POS. Only explicit word-slot PWN derivational links; never use similarity-to or its hypernyms."""
import pathlib,sys,hashlib,gzip,zipfile,collections,json,time
def generate(pwn):
 pin=hashlib.file_digest(open(pwn,'rb'),'sha256').hexdigest();assert pin=='cbda5ea6eef7f36a97a43d4a75f85e07fccbb4f23657d27b4ccbc93e2646ab59'
 z=zipfile.ZipFile(pwn);S={};E=set()
 for p,n in [('n','noun'),('v','verb'),('a','adj'),('r','adv')]:
  for x in z.read('wordnet/data.'+n).decode().splitlines():
   if not x[:8].isdigit():continue
   v=x.split('|')[0].split();s=v[0]+'-'+p;k=int(v[3],16);S[s]=[v[4+i*2].replace('_',' ').lower() for i in range(k)];idx=4+2*k
   for i in range(int(v[idx])):
    rel,o,op,pair=v[idx+1+4*i:idx+5+4*i]
    if rel!='+' or pair=='0000':continue
    a,b=int(pair[:2],16)-1,int(pair[2:],16)-1;t=o+'-'+op.replace('s','a')
    if t[-1]=='a' and p in ('n','v','r'):E.add((t,b,s,a))
    if p=='a' and t[-1] in ('n','v','r'):E.add((s,a,t,b))
 rows=[]
 for t,ti,s,si in sorted(E):
  if s not in S or t not in S or not(0<=ti<len(S[t]) and 0<=si<len(S[s])):continue
  rows.append([t,ti,s,si,S[t][ti],S[s][si]])
 return rows
if __name__=='__main__':
 tm=time.monotonic();rr=generate(sys.argv[1]);out=gzip.compress(json.dumps(rr,ensure_ascii=False,separators=(',',':')).encode(),mtime=0);pathlib.Path(sys.argv[2]).write_bytes(out);print('rows',len(rr),'targets',len({r[0] for r in rr}),'s',round(time.monotonic()-tm,2),'sha',hashlib.sha256(out).hexdigest())
