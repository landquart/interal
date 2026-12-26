from r24prep import *
import xml.etree.ElementTree as E,tarfile,unicodedata
z=zipfile.ZipFile(A/'wordnet.zip');L=collections.defaultdict(set);G={};V={};ptr={}; pp={'noun':'N','verb':'V','adj':'A','adv':'R'}
for typ,lc in pp.items():
 for b in z.open('wordnet/data.'+typ):
  if not b[:1].isdigit():continue
  x,_,g=b.decode().strip().partition(' | ');v=x.split();n=int(v[3],16);sn=v[0]+'-'+('a' if v[2]=='s' else v[2]);W=[v[4+2*i].split('(')[0] for i in range(n)];V[sn]=W;G[sn]=g.split('; "')[0].strip();ptr[sn]=[]
  for w in W:L['en',w,lc].add(sn)
  j=4+n*2
  for k in range(int(v[j])):
   sym,off,pt,st=v[j+1+k*4:j+5+k*4];ptr[sn].append((sym,off+'-'+('a' if pt=='s' else pt),int(st[:2],16),int(st[2:],16)))
oz=zipfile.ZipFile(A/'omw-1.4.zip')
for name in [s for s in oz.namelist() if s.endswith(('wn-data-spa.tab','wn-data-fra.tab','wn-data-ita.tab'))]:
 l={'spa':'es','fra':'fr','ita':'it'}[name[-7:-4]]
 for b in oz.open(name):
  a=b.decode().rstrip('\r\n').split('\t')
  if len(a)==3 and a[1].endswith('lemma') and a[0] in G:L[l,a[2],a[0][-1].upper()].add(a[0])
imap=dict(s.rstrip().split('\t') for s in open(A/'cili-map.tsv') if '\t' in s)
ge=E.parse(tarfile.open(A/'odenet.txz').extractfile('odenet-1.4/deWordNet.xml'));gs={s.get('id'):imap.get(s.get('ili')) for s in ge.iter('Synset')}
for el in ge.iter('LexicalEntry'):
 lm=el.find('Lemma')
 if lm is not None:
  for se in el.findall('Sense'):
   sn=gs.get(se.get('synset'))
   if sn in G:L['de',lm.get('writtenForm'),sn[-1].upper()].add(sn)
sk={v[0]:(v[1]+'-'+{'1':'n','2':'v','3':'a','4':'r','5':'a'}[v[0].split('%')[-1][0]]) for b in z.open('wordnet/index.sense') if (v:=b.decode().split())}
for m in E.parse(A/'ru-ili.xml').iter('match'):
 ru=m.find('rwn-synset');w=m.find('wn-synset')
 if ru is None or w is None:continue
 ss={sk[t.get('key')] for t in w.findall('lemma') if t.get('key') in sk}
 if len(ss)==1:
  sn=next(iter(ss))
  for t in ru.findall('sense'):L['ru',t.get('name','').lower(),sn[-1].upper()].add(sn)
a=sqlite3.connect('file:/tmp/d424-r24-verified.sqlite?mode=ro',uri=True)
out={};context={};stop=set('the for and that with from being especially person people which one such use also something used having pertaining relating manner quality other action thing like state into form what usually without someone make specific become'.split())
def tok(s):return {w for w in re.findall(r'[a-z]{4,}',s.lower()) if w not in stop}
for (l,i),row in R.items():
 n,w,p,cp,pb,g,le,ps,ad=row;k=f'GLeMM2:{l}:{n}'
 if a.execute('select status from derivative_scope_ledger_r24 where source_row_id=?',(k,)).fetchone()[0]!='needs_evidence':continue
 cb=sorted(L[l,w,cp]);bases=sorted(L[l,p,pb]);rels=[]
 for x in cb:
  for sym,y,j,h in ptr[x]:
   if y not in bases or sym not in ('@','@i','!','+','\\','*','&','~','~i','%p','#p','^'):continue
   if j or h:
    if l!='en' or not(j and h) or V[x][j-1]!=w or V[y][h-1]!=p:continue
   rels.append((x,y,sym,G[x],G[y]))
 out[k]=rels
 context[k]=[[(sn,G[sn]) for sn in cb],[(sn,G[sn]) for sn in bases]]
assert len(out)==904
json.dump(out,open('/tmp/r25-rel-private.json','w'));json.dump(context,open('/tmp/r25-gloss-private.json','w'))
print('with both/glosses',sum(bool(c and b) for c,b in context.values()),'with pointer',sum(bool(v) for v in out.values()))
for (l,i),v in R.items():
 k=f'GLeMM2:{l}:{v[0]}'
 if out.get(k):
  print(l,i,v[1],v[2],v[5][:55],v[7][0][2][:45],'|',str([(q[2],q[3][:48],q[4][:55]) for q in out[k]])[:280])
