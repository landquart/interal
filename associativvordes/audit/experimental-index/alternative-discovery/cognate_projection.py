#!/usr/bin/env python3
"""Independent cross-language projection of exact lexical relations; require national morphological stem evidence.
Character signatures rank discovery only, never decide etymology, root boundaries or national admissibility.
"""
import collections,sqlite3,zipfile,bz2,unicodedata,re,glob,time,json,random,pathlib,gzip,hashlib,sys
from probe import parse_wn
from morphological import read_words,norm,pos
RU=dict(zip('абвгдежзийклмнопрстуфхцчшщъыьэюя',['a','b','v','g','d','e','zh','z','i','j','k','l','m','n','o','p','r','s','t','u','f','h','c','ch','sh','sch','','y','','e','yu','ya']));RU['ё']='e'
def sig(w):return ''.join(RU.get(c,c) for c in unicodedata.normalize('NFKD',norm(w)) if c.isalpha())
def grams(w,n):return {w[i:i+n] for i in range(len(w)-n+1)}
def skeleton(w):return ''.join(c for c in w if c not in 'aeiouyj')
def compare(a,b):
 sa,sb=sig(a),sig(b)
 if min(len(sa),len(sb))<3:return False
 return bool(grams(sa,4)&grams(sb,4)) or (len(sa)>=4 and len(sb)>=4 and bool(grams(skeleton(sa),3)&grams(skeleton(sb),3)) and bool(grams(sa,3)&grams(sb,3)))
def generate(D,glemm):
 start=time.monotonic();S,M,exc=parse_wn(D/'wordnet.zip');W=read_words(D,S,M);srcs=collections.defaultdict(list)
 for src,(ws,_,ps) in S.items():
  for rel,t,pair in ps:
   if rel!='+' or t not in S or t[-1] not in 'nv' or pair=='0000': continue
   j=int(pair[:2],16)-1
   if 0<=j<len(ws) and ' ' not in ws[j]:srcs[src].append((t,ws[j],pair))
 print('source synsets',len(srcs),flush=True);T=collections.defaultdict(list)
 for l,ww in W.items():
  if l=='en':continue
  for (w,p),ss in ww.items():
   if not w.isalpha():continue
   for s in ss:
    if s in srcs:T[l,w,p].append(s)
 z=zipfile.ZipFile(glemm);N={'de':'deu','fr':'fra','es':'esp','it':'ita','ru':'rus'};R=set();G=collections.defaultdict(set);counts={}
 for l,lf in N.items():
  c=collections.Counter();path='GLeMM/'+lf+'/defs.tsv.bz2'
  with bz2.BZ2File(z.open(path)) as f:
   f.readline()
   for i,raw in enumerate(f,2):
    c['rows']+=1;v=raw.decode().rstrip('\r\n').split('\t');
    if len(v)!=9:continue
    a,ap,b,bp,st=norm(v[0]),pos(v[1]),norm(v[2]),pos(v[3]),norm(v[4]);
    if len(st)<3 or len(a)<3 or not a.isalpha() or a==b:continue
    # A morph stem must be documented and its base word explicitly mentioned in definition2.
    if a not in set(re.findall(r"[^\W\d_]+",norm(v[8]),flags=re.UNICODE)):continue
    for w,p in [(a,ap),(b,bp)]:
     for s in T.get((l,w,p),()):
      G[s].add((l,w,st,i,a,b));c['source_stem_evidence']+=1
  counts[l]=dict(c);print(l,c,round(time.monotonic()-start,2),flush=True)
 for s,variants in G.items():
  for t,en,pa in srcs[s]:
   # source translation may be a false counterpart; retain only phonetic-form cue and morphology, no lexical membership yet.
   for l,w,st,i,a,b in variants:
    if compare(en,st):R.add((t,l,w,s,en,pa,st,i,a,b))
 # deduplicate route: retain earliest national row per candidate relation
 rr={}
 for row in sorted(R):rr.setdefault(row[:6],row)
 return sorted(rr.values()),S,counts,round(time.monotonic()-start,3)
def evaluate(D,O,R):
 c=sqlite3.connect('file:'+str(D/'recovered-r78-final.sqlite')+'?mode=ro',uri=True);G={f:set(json.loads(g)) for f,g in c.execute('select family,gold_targets from candidate_selector_reference_holdout')};old={f for f,v in G.items() if v};roots=dict(c.execute('select native_family,root from reference140_family'));W=collections.defaultdict(set)
 for f,l,w in c.execute("select native_family,lang,word from reference140_member where source_role in ('representative','member')"):W[l,norm(w)].add(f)
 for f,root,m,t,refs,ds in json.load(open(D/'r79-frozen-holdout-extension.json')):G[f].add(t)
 prev=set(json.load(open(D/'r79-extended-benchmark.json'))['witnesses'])
 for v in json.load(open(O/'benchmark.json'))['stats'].values():prev.update(v['witnesses'])
 nat=json.load(open(O/'national-benchmark.json'))['stats'];prev.update(nat['pointer_and_national_morph']['witnesses'])
 mm={}
 for row in R:
  t,l,w=row[:3]
  for f in W[l,w]:
   if t in G.get(f,set()):mm.setdefault(f,row)
 return {'strict_projection':len(mm),'prior_union':len(prev),'prior_old':len(old&prev),'union':len(prev|mm.keys()),'union_old':len(old&(prev|mm.keys())),'novel_witnesses':{roots[f]:mm[f] for f in sorted(set(mm)-prev)},'all_witnesses':mm}
def main():
 import argparse;p=argparse.ArgumentParser();p.add_argument('--sources',required=True);p.add_argument('--out',required=True);p.add_argument('--glemm',required=True);args=p.parse_args();D=pathlib.Path(args.sources);O=pathlib.Path(args.out);g=args.glemm;R,S,counts,secs=generate(D,g);print('routes',len(R),'seconds',secs,flush=True);result=evaluate(D,O,R);result['generation_counts']=counts;result['generation_seconds']=secs;result['routes']=len(R);packed=gzip.compress(json.dumps(R,ensure_ascii=False,separators=(',',':')).encode(),mtime=0);(O/'projection-pool.local.json.gz').write_bytes(packed);result['pool_sha256']=hashlib.sha256(packed).hexdigest();(O/'projection-benchmark.json').write_text(json.dumps(result,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n');print({k:v for k,v in result.items() if k!='all_witnesses'},flush=True)
 rng=random.Random(137);samp=[{'route':x,'target_words':S[x[0]][0],'target_gloss':S[x[0]][1],'source_words':S[x[3]][0],'source_gloss':S[x[3]][1]} for x in rng.sample(R,min(20,len(R)))];(O/'projection-sample.private.json').write_text(json.dumps(samp,ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':main()
