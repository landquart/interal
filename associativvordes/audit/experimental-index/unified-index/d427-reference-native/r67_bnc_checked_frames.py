"""Concordances only from exact original BNC+publisher wordform/doc matches. Private context, no original text sent to Git."""
import collections as C,gzip,hashlib,html,io,json,lzma,pathlib,re,sys,zipfile,heapq
D,B,out=map(pathlib.Path,sys.argv[1:]);H=lambda f:hashlib.file_digest(open(f,'rb'),'sha256').hexdigest()
pins={'bnc-clean2.num':'5d6e12ca8cb5c298cc2c9fcb20348a3b626b65c3e7f20f5b45d2fb74a40de28e','bnc-doc.num.xz':'c1d7352198fdd0fb319b18218ba2796ed57605d2b6142d98a0301d74e6af3040','en_lookup.gz':'8b5c845960584fdf72291e4f70f0a5e4401568492f4e090c013eec00d67bda05','edition.zip':'5e803cc76ac2cf89260688ec93f60c6a0389ea08a5aea427057acad0c30901f5'}
for k,h in pins.items():assert H(B/k)==h,k
data=gzip.decompress((D/'bnc-exact-independent-document-control-links.jsonl.gz').read_bytes());assert hashlib.sha256(data).hexdigest()=='6b0cf2a6abbe1f290037483959159a145b8b9272fc4c33d43c8d1969249d4af0'
DID={q['legacy_length_not_identity']:q['document'] for q in map(json.loads,data.splitlines()) if q['raw_has_two_independent_control_matches'] and sum(map(len,q['matched_controls']))==sum(map(len,q['controls_both_sources_nonzero_or_present']))};assert len(DID)==len(set(DID.values()))==674
A=tuple(s.encode() for s in 'the and of in was were from because could more without there near through after before never always they you'.split());B2=tuple(s.encode() for s in 'been between these those other which whether when into across against sometimes inside outside above below under almost still although'.split());ctr=set(A+B2)
targets=set('syllable martyr mummy bard space place eagle flute copy cause reason motive colony colonist skin lung liver hair pile present introduce navy colonize justify govern command captain effect art history anatomy code poet poesy hunt chase factor meaning write government root founder fear menace conquer'.split())
lookup=json.load(gzip.open(B/'en_lookup.gz'));forms={}
for row in (B/'bnc-clean2.num').open():
 f=row.partition('\t')[0];w=lookup.get(f,f)
 if w in targets:forms[f.encode()]=w
legacy=C.defaultdict(dict);dupe=set();last=None;seen=set()
with lzma.open(B/'bnc-doc.num.xz','rb') as f:
 for j,b in enumerate(f,1):
  w,n,x=b.rstrip().split();x=int(x)
  if x not in DID:continue
  if last!=w:last=w;seen=set()
  if x in seen:dupe.add(x)
  seen.add(x)
  if w in forms or w in ctr:legacy[x][w]=(j,int(n))
for x in dupe:DID.pop(x,None)
cp=re.compile(rb'<w\b[^>]*>\s*('+b'|'.join(sorted(ctr))+rb')\s*</w>',re.I);tg=re.compile(rb'<w\b([^>]*)>([^<]*)</w>');ss=re.compile(rb'<s\b[^>]*\bn="(\d+)"[^>]*>.*?</s>',re.S);at=re.compile(rb'([a-zA-Z5]+)="([^"]*)"');fast=re.compile(rb'>\s*(?:'+b'|'.join(sorted(forms))+rb')\s*</w>',re.I)
count=C.Counter();qs=C.defaultdict(list);eligible=0
with zipfile.ZipFile(B/'edition.zip') as z:
 for old,doc in sorted(DID.items()):
  b=z.read(doc);ctrl=C.Counter(w.lower() for w in cp.findall(b));assert all(ctrl[w]==legacy[old].get(w,(0,0))[1] for w in ctr);assert min(sum(ctrl[w]>0 for w in g) for g in (A,B2))>=10 and sum(ctrl[w]>0 for w in ctr)>=22
  dest=C.defaultdict(list);dh=hashlib.sha256(b).hexdigest()
  for s in ss.finditer(b):
   if not fast.search(s[0]):continue
   tok=list(tg.finditer(s[0]));ws=[html.unescape(m[2].decode()).strip() for m in tok]
   for i,x in enumerate(ws):
    fv=x.casefold().encode();w=forms.get(fv)
    if w is None or fv not in legacy[old]:continue
    a=dict(at.findall(tok[i][1]));pos=a.get(b'pos',b'').decode().upper();c5=a.get(b'c5',b'');yes=a.get(b'hw',b'').decode()==w and pos in ('SUBST','VERB','ADJ') and b'-' not in c5 and c5!=b'NP0'
    dest[fv].append((yes,w,pos,s[1].decode(),i+1,(' '.join(ws[max(0,i-8):i])+' <'+x+'> '+' '.join(ws[i+1:i+9]))))
  for fv,aa in dest.items():
   j,expect=legacy[old][fv]
   if len(aa)!=expect:continue
   for yes,w,pos,sid,i,ctx in aa:
    if not yes:continue
    k=w+'/'+pos;addr=[doc,dh,sid,i,j];ra=int.from_bytes(hashlib.sha256(json.dumps(['R67:BNC',k,*addr],separators=(',',':')).encode()).digest(),'big')
    count[k]+=1;q=qs[k];v=(-ra,addr,ctx)
    if len(q)<96:heapq.heappush(q,v)
    elif q[0][0]<-ra:heapq.heapreplace(q,v)
  eligible+=1
out.write_text(json.dumps(dict(pins=pins,docs=eligible,N=95796123,hits={k:{'M':count[k],'sample':[[i,*addr,t] for i,(_,addr,t) in enumerate(sorted(q,reverse=True))]} for k,q in qs.items()}),ensure_ascii=False));print('BNC',eligible,{k:v for k,v in count.items() if k.split('/')[0] in ('syllable','space','mummy','martyr','cause','copy','present','eagle','flute','pile')})
