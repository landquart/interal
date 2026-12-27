"""Six-language morphology+lexical pointer candidate discovery; no automatic family or root classification.
Raw lexical sources remain local; public output contains only candidate synset IDs and source row addresses.
"""
import collections,hashlib,json,pathlib,sqlite3,sys,tarfile,time,xml.etree.ElementTree as ET,zipfile
HERE=pathlib.Path(__file__).parent
LANG={'en':'eng','fr':'fra','es':'spa','it':'ita','de':'deu','ru':'rus'}
PINS={'wordnet.zip':'cbda5ea6eef7f36a97a43d4a75f85e07fccbb4f23657d27b4ccbc93e2646ab59','omw-1.4.zip':'3b941e664852f3297b6040236626065796a2aaf7d7f9eec8779a3beaa1096c2d','odenet.txz':'d55407c48056ab3bc20d14d4d376de1799541fa0c9e34a82617dbb531c67ba2b','ili-map-pwn30.tab':'13b6741395a8bdf20e5a19686ffa49167653696d4f523db17a79dce3211a6627','ruwordnet.db':'584892becc590ab287aa5eb407204962f8ccb58283482fbbbe9e1a75b6d1bd53','eng.derivational.v1.tsv':'5920edacc1888b14464fc5cd96beea0a721221d56d1dc0e49de22f4c7c537c50','fra.derivational.v1.tsv':'eaf40688e3175f21d05ee89fe3669d6f3b224e6a99b43260e24e0e1744563447','spa.derivational.v1.tsv':'1f1d98ec6ffa7ba1ef55dcae1db3d98931f749db5390c810887c71f80a20d519','ita.derivational.v1.tsv':'b0988c57afdaef185bf6d9e557f994d9c960b634eb6cf9f5040c1de02f66ed99','deu.derivational.v1.tsv':'21a5fb2432e14fd995cc3ce1b44fef0f975c25c2e8368232df006395cf97033c','rus.derivational.v1.tsv':'ad3c778df01ee168cb5fbebc25ef9d02195ce2337feb29e8b70405af4a6419a0'}
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main(out,private_targets=None):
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
 G=collections.defaultdict(lambda:collections.defaultdict(set));stats={}
 for l,lang in LANG.items():
  seen=0;n=0
  for i,line in enumerate((HERE/(lang+'.derivational.v1.tsv')).open(encoding='utf-8'),1):
   a=line.rstrip('\n').split('\t');
   if len(a)!=6:continue
   p,w,pp,cp,aff,side=a;seen+=1;pp=pos(pp);cp=pos(cp)
   if pp not in ('n','v') or not aff or side not in ('prefix','suffix') or p==w:continue
   for cs in W[l].get((w,cp),()):
    for ps in W[l].get((p,pp),()):
     for ci,pi,k in P.get((cs,ps),()):
      if l=='en' and (words[cs][ci],words[ps][pi])!=(w,p):continue
      G[cs,ps,ci,pi,k][l].add(i);n+=1
  stats[l]={'source_rows':seen,'matched_lexical_pointers':n,'mapped_word_pos':len(W[l])}
 # At least three languages is a discovery screen for ordinary candidates, not an acceptance rule for hybrid candidates.
 result=[]
 for (cs,ps,ci,pi,k),langs in sorted(G.items()):
  if len(langs)>=3:result.append({'target_synset':ps,'derivative_synset':cs,'english_pointer':[ci,pi,k],'language_rows':{l:sorted(v) for l,v in sorted(langs.items())},'status':'discovery_only_no_root_or_membership_claim'})
 # Independent hybrid discovery: four current target lexicon languages plus a derivational pointer in a separate language.
 # This is deliberately a broad retrieval pool, not evidence that any direct form shares a candidate root.
 direct=collections.defaultdict(set)
 for l,vals in W.items():
  for (w,pn),ss in vals.items():
   if pn in ('n','v'):
    for sy in ss:direct[sy].add(l)
 hybrid=[]
 for (cs,ps,ci,pi,k),langs in sorted(G.items()):
  elig={l:sorted(v) for l,v in langs.items() if len(direct[ps]-{l})>=4}
  if elig:hybrid.append({'target_synset':ps,'derivative_synset':cs,'english_pointer':[ci,pi,k],'direct_lexical_languages':sorted(direct[ps]),'derivative_language_rows':elig,'status':'hybrid_discovery_only_no_common_root_or_primary_claim'})
 if private_targets:
  syset={r['target_synset'] for r in result+hybrid}; local=collections.defaultdict(lambda:collections.defaultdict(set))
  for l,vals in W.items():
   for (w,pn),ss in vals.items():
    if pn in ('n','v'):
     for sy in ss&syset:local[sy][l].add(w)
  pathlib.Path(private_targets).write_text(json.dumps({s:{l:sorted(w) for l,w in sorted(val.items())} for s,val in sorted(local.items())},ensure_ascii=False,separators=(',',':'),sort_keys=True))
 res={'source_pins':PINS,'summary':{'languages':stats,'ordinary_screen_rows':len(result),'ordinary_target_synsets':len({r['target_synset'] for r in result}),'hybrid_broad_rows':len(hybrid),'hybrid_target_synsets':len({r['target_synset'] for r in hybrid})},'ordinary':result,'hybrid_broad':hybrid};pathlib.Path(out).write_text(json.dumps(res,ensure_ascii=False,separators=(',',':'),sort_keys=True));print(json.dumps(res['summary'],ensure_ascii=False), 'seconds',round(time.monotonic()-start,3))
if __name__=='__main__':main(*sys.argv[1:])
