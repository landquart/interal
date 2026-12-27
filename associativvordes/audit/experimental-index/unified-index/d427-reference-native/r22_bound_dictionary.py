"""Six-language morphology+lexical pointer candidate discovery; no automatic family or root classification.
Raw lexical sources remain local; public output contains only candidate synset IDs and source row addresses.
"""
import collections,hashlib,json,pathlib,sqlite3,sys,tarfile,time,xml.etree.ElementTree as ET,zipfile
HERE=pathlib.Path(__file__).parent
LANG={'en':'eng','fr':'fra','es':'spa','it':'ita','de':'deu','ru':'rus'}
PINS={'wordnet.zip':'cbda5ea6eef7f36a97a43d4a75f85e07fccbb4f23657d27b4ccbc93e2646ab59','omw-1.4.zip':'3b941e664852f3297b6040236626065796a2aaf7d7f9eec8779a3beaa1096c2d','odenet.txz':'d55407c48056ab3bc20d14d4d376de1799541fa0c9e34a82617dbb531c67ba2b','ili-map-pwn30.tab':'13b6741395a8bdf20e5a19686ffa49167653696d4f523db17a79dce3211a6627','ruwordnet.db':'584892becc590ab287aa5eb407204962f8ccb58283482fbbbe9e1a75b6d1bd53','eng.derivational.v1.tsv':'5920edacc1888b14464fc5cd96beea0a721221d56d1dc0e49de22f4c7c537c50','fra.derivational.v1.tsv':'eaf40688e3175f21d05ee89fe3669d6f3b224e6a99b43260e24e0e1744563447','spa.derivational.v1.tsv':'1f1d98ec6ffa7ba1ef55dcae1db3d98931f749db5390c810887c71f80a20d519','ita.derivational.v1.tsv':'b0988c57afdaef185bf6d9e557f994d9c960b634eb6cf9f5040c1de02f66ed99','deu.derivational.v1.tsv':'21a5fb2432e14fd995cc3ce1b44fef0f975c25c2e8368232df006395cf97033c','rus.derivational.v1.tsv':'ad3c778df01ee168cb5fbebc25ef9d02195ce2337feb29e8b70405af4a6419a0'}
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def load_lexical():
 start=time.monotonic()
 for n,pin in PINS.items():assert sha(HERE/n)==pin,n
 z=zipfile.ZipFile(HERE/'wordnet.zip');words={};pointers=[]
 def pos(p):return 'a' if p.lower() in ('j','s','a') else p.lower()
 for f in ('noun','verb','adj','adv'):
  for x in z.read('wordnet/data.'+f).decode().splitlines():
   if not x or not x[0].isdigit():continue
   d=x.split('|',1)[0].split();n=int(d[3],16);key=d[0]+'-'+pos(d[2]);words[key]=[d[4+2*i].replace('_',' ') for i in range(n)];k=4+2*n;np=int(d[k]);
   for j in range(np):
    p,off,pn,ij=d[k+1+4*j:k+5+4*j]
    if p in ('+','\\') and pn in ('n','v') and ij!='0000':
     ci,pi=int(ij[:2],16)-1,int(ij[2:],16)-1
     if 0<=ci<n and pi>=0:pointers.append((key,off+'-'+pn,p,ci,pi))
 P=collections.defaultdict(list)
 for cs,ps,k,i,j in pointers:
  if ps in words and j<len(words[ps]):P[cs,ps].append((i,j,k))
 def new():return collections.defaultdict(set)
 W={l:new() for l in LANG}
 for sy,ws in words.items():
  for w in ws:W['en'][w,sy[-1]].add(sy)
 om=zipfile.ZipFile(HERE/'omw-1.4.zip');paths={'fr':'omw-1.4/fra/wn-data-fra.tab','it':'omw-1.4/ita/wn-data-ita.tab','es':'omw-1.4/mcr/wn-data-spa.tab'}
 for l,p in paths.items():
  for line in om.read(p).decode().splitlines():
   a=line.split('\t');
   if len(a)!=3 or a[1].split(':')[-1]!='lemma':continue
   sy=a[0][:-1]+pos(a[0][-1]);w=a[2].replace('_',' ')
   if sy in words:W[l][w,sy[-1]].add(sy)
 # German Lemma -> actual source Synset ILI -> PWN3.0 mapping (OdeNet 1.4).
 ili=collections.defaultdict(set)
 for line in (HERE/'ili-map-pwn30.tab').read_text().splitlines():
  a=line.split('\t');
  if len(a)>=2:
   s=a[1][:-1]+pos(a[1][-1]);
   if s in words:ili[a[0]].add(s)
 with tarfile.open(HERE/'odenet.txz') as t:xml=ET.parse(t.extractfile('odenet-1.4/deWordNet.xml'))
 dm={x.get('id'):ili.get(x.get('ili'),set()) for x in xml.iter('Synset')}
 for e in xml.iter('LexicalEntry'):
  lemma=e.find('Lemma')
  if lemma is None:continue
  w,p=lemma.get('writtenForm'),pos(lemma.get('partOfSpeech',''))
  for x in e.findall('Sense'):
   for s in dm.get(x.get('synset'),()):
    if p==s[-1]:W['de'][w,p].add(s)
 # RuWordNet 2021 wrapper SQLite is independently versioned (not the older D426 binary).
 # Uppercase lemmas are casefolded only for retrieval; a Russian hit needs native lexical review later.
 rc=sqlite3.connect(HERE/'ruwordnet.db');
 for w,p,s in rc.execute('select s.lemma,t.part_of_speech,i.wn_id from sense s join synset t on t.id=s.synset_id join interlingual_index_relation i on i.ruwn_id=t.id'):
  if not w or not p or not s:continue
  pn=pos(p);sy=s[:-1]+pos(s[-1]);
  if sy in words and pn==sy[-1]:W['ru'][w.lower(),pn].add(sy)
 rc.close()

 return words,P,W
