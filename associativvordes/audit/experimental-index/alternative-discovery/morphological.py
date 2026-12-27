#!/usr/bin/env python3
"""Independent national morphology and dictionary-definition association retrieval.
Generation only uses GLeMM, OMW/OdeNet/RuWordNet and WordNet; no reference data.
Outputs are source pointers to hypotheses, not accepted members or roots.
"""
import collections,sqlite3,zipfile,tarfile,xml.etree.ElementTree as ET,bz2,unicodedata,re,glob,time,json,random,pathlib,gzip,hashlib,sys
from probe import parse_wn

def norm(w):return unicodedata.normalize('NFC',w).lower().strip().replace('_',' ')
def pos(p):return 'a' if p.lower() in ('j','s','a') else p.lower()
def read_words(D,S,M):
 W={l:collections.defaultdict(set) for l in ['en','de','fr','es','it','ru']}
 for (p,w),ss in M.items():W['en'][norm(w),p]|=ss
 om=zipfile.ZipFile(D/'omw-1.4.zip');paths={'fr':'omw-1.4/fra/wn-data-fra.tab','it':'omw-1.4/ita/wn-data-ita.tab','es':'omw-1.4/mcr/wn-data-spa.tab'}
 for l,p in paths.items():
  for line in om.read(p).decode().splitlines():
   a=line.split('\t')
   if len(a)==3 and a[1].split(':')[-1]=='lemma':
    s=a[0][:-1]+pos(a[0][-1]);w=norm(a[2])
    if s in S:W[l][w,s[-1]].add(s)
 ili=collections.defaultdict(set)
 for line in (D/'ili-map-pwn30.tab').read_text().splitlines():
  a=line.split('\t')
  if len(a)>=2:
   s=a[1][:-1]+pos(a[1][-1])
   if s in S:ili[a[0]].add(s)
 with tarfile.open(D/'odenet.txz') as t:xml=ET.parse(t.extractfile('odenet-1.4/deWordNet.xml'))
 dm={x.get('id'):ili.get(x.get('ili'),set()) for x in xml.iter('Synset')}
 for e in xml.iter('LexicalEntry'):
  lemma=e.find('Lemma')
  if lemma is None:continue
  w,p=norm(lemma.get('writtenForm')),pos(lemma.get('partOfSpeech',''))
  for x in e.findall('Sense'):
   for s in dm.get(x.get('synset'),()):
    if p==s[-1]:W['de'][w,p].add(s)
 rc=sqlite3.connect('file:'+str(D/'ruwordnet.db')+'?mode=ro',uri=True)
 for w,p,s in rc.execute('select s.lemma,t.part_of_speech,i.wn_id from sense s join synset t on t.id=s.synset_id join interlingual_index_relation i on i.ruwn_id=t.id'):
  if not w or not p or not s:continue
  pn=pos(p);sy=s[:-1]+pos(s[-1]);
  if sy in S and pn==sy[-1]:W['ru'][norm(w),pn].add(sy)
 rc.close();return W

def generate(D,glemm):
 start=time.monotonic();S,M,exc=parse_wn(D/'wordnet.zip');W=read_words(D,S,M);print('national mapping',[(l,len(w)) for l,w in W.items()],round(time.monotonic()-start,2),flush=True)
 # Actual pointer by synset pair & direction, retain exact source word slots in English.
 P=collections.defaultdict(set)
 for s,(ws,_,ps) in S.items():
  for rel,t,pair in ps:
   if rel not in ('+','\\') or t not in S or pair=='0000':continue
   i,j=int(pair[:2],16)-1,int(pair[2:],16)-1
   if not(0<=i<len(ws) and 0<=j<len(S[t][0])):continue
   sw,tw=ws[i],S[t][0][j]
   P[s,t].add((sw,tw));P[t,s].add((tw,sw))
 z=zipfile.ZipFile(glemm);N={'en':'eng','de':'deu','fr':'fra','es':'esp','it':'ita','ru':'rus'};R=collections.defaultdict(set);stats={}
 for l,lf in N.items():
  count=collections.Counter();path='GLeMM/'+lf+'/defs.tsv.bz2'
  with bz2.BZ2File(z.open(path)) as f:
   f.readline()
   for i,raw in enumerate(f,2):
    count['rows']+=1;c=raw.decode().rstrip('\r\n').split('\t');
    if len(c)!=9:continue
    a,ap,b,bp,st=norm(c[0]),pos(c[1]),norm(c[2]),pos(c[3]),norm(c[4]);
    if ap not in ('n','v') or a==b or len(st)<3 or len(a)<3 or ' ' in a or not a.isalpha():continue
    ts=W[l].get((a,ap),());ss=W[l].get((b,bp),());
    if not ts:continue
    # WordNet semantic route additionally corroborated by national morphological pair.
    links=set()
    for t in ts:
     for s in ss:
      if not P.get((s,t)):continue
      if l=='en' and (b,a) not in P[s,t]:continue
      links.add(t);R['pointer_and_national_morph'].add((t,l,b,a,ap,bp,i,s,st));count['pointer']+=1
    # Exact headword occurrence in lemmatized definition (not substring); no claim of sense for polysemy.
    words=set(re.findall(r"[^\W\d_]+",norm(c[8]),flags=re.UNICODE))
    if a not in words:continue
    for t in ts:
     # Prefer independent exact pointer or monosemous BASE target when no pointer.
     if t in links:continue
     kind='definition_unique_base' if len(ts)==1 else 'definition_ambiguous_base'
     R[kind].add((t,l,b,a,ap,bp,i,None,st));count[kind]+=1
  stats[l]=dict(count);print(l,dict(count),round(time.monotonic()-start,2),flush=True)
 # Broaden + lexical pairs through exact source-synset translations, but route only where national edge documented in MorphyNet/GLeMM.
 # (Independent baseline expansion is recorded separately from national etymological acceptance.)
 output={k:sorted(v) for k,v in sorted(R.items())};return output,stats,S,W

def evaluate(db,R,extension,base,probe_result):
 c=sqlite3.connect('file:'+str(db)+'?mode=ro',uri=True);G={f:set(json.loads(g)) for f,g in c.execute('select family,gold_targets from candidate_selector_reference_holdout')};old={f for f,v in G.items() if v};roots=dict(c.execute('select native_family,root from reference140_family'));W=collections.defaultdict(set)
 for f,l,w in c.execute("select native_family,lang,word from reference140_member where source_role in ('representative','member')"):W[l,norm(w)].add(f)
 for f,root,m,t,refs,ds in json.load(open(extension)):assert not G[f];G[f].add(t)
 prev=set(json.load(open(base))['witnesses']);previous_alt=set()
 for v in json.load(open(probe_result))['stats'].values():previous_alt.update(v['witnesses'])
 start=prev|previous_alt;stats={};allm={}
 for k,v in sorted(R.items()):
  mm={}
  for row in v:
   t,l,w=row[:3]
   for f in W[l,w]:
    if t in G.get(f,set()):mm.setdefault(f,row)
  stats[k]={'matched':len(mm),'original_matched':len(old&mm.keys()),'novel_vs_astra':len(set(mm)-prev),'novel_vs_union':len(set(mm)-start),'old_novel_vs_union':len(old&mm.keys()-start),'witnesses':mm};allm.update(mm)
 summary={'base_union_original':len(old&start),'base_union_extended':len(start),'new_original':len(old&(start|set(allm))),'new_extended':len(start|set(allm)),'delta_original':len(old&allm.keys()-start),'delta_extended':len(set(allm)-start),'delta_witnesses':{roots[f]:allm[f] for f in sorted(set(allm)-start)},'stats':stats};print(json.dumps({k:v for k,v in summary.items() if k!='stats'},ensure_ascii=False),flush=True);return summary

def main():
 import argparse;p=argparse.ArgumentParser();p.add_argument('--sources',required=True);p.add_argument('--out',required=True);p.add_argument('--glemm',required=True);args=p.parse_args();d=pathlib.Path(args.sources);o=pathlib.Path(args.out);g=args.glemm;R,stats,S,W=generate(d,g);print('total routes',[(k,len(v)) for k,v in R.items()],flush=True);packed=gzip.compress(json.dumps(R,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode(),mtime=0);(o/'national-pool.local.json.gz').write_bytes(packed);print('pool SHA256',hashlib.sha256(packed).hexdigest());result=evaluate(d/'recovered-r78-final.sqlite',R,d/'r79-frozen-holdout-extension.json',d/'r79-extended-benchmark.json',o/'benchmark.json');result['generation_counts']=stats;(o/'national-benchmark.json').write_text(json.dumps(result,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n')
 rng=random.Random(137);samples={}
 for k,rows in R.items():
  # Sample per branch, independently of reference. Attach gloss only locally.
  samples[k]=[{'route':x,'target_words':S[x[0]][0],'target_gloss':S[x[0]][1],'source_gloss':S[x[7]][1] if x[7] else ''} for x in rng.sample(rows,min(20,len(rows)))]
 (o/'national-sample.private.json').write_text(json.dumps(samples,ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':main()
