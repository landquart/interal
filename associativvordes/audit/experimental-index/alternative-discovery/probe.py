#!/usr/bin/env python3
"""Independent WordNet lexical derivation and definition-head retrieval, benchmark only after generation.
No reference family IDs, labels, or database are used during generate(). This is a retrieval heuristic, not family admission.
"""
import zipfile,collections,re,sqlite3,json,time,random,unicodedata,argparse,hashlib,pathlib,gzip

def parse_wn(wn):
 z=zipfile.ZipFile(wn);S={};M=collections.defaultdict(set);exc={'n':collections.defaultdict(set),'v':collections.defaultdict(set)}
 for p,name in [('n','noun'),('v','verb'),('a','adj'),('r','adv')]:
  for b in z.read('wordnet/data.'+name).decode().splitlines():
   if not b[:8].isdigit():continue
   left,_,gl=b.partition('|');a=left.split();n=int(a[3],16);k=4+2*n;ws=[a[4+i*2].replace('_',' ').lower() for i in range(n)];t=a[0]+'-'+p;ps=[]
   for i in range(int(a[k])):
    x,off,pn,pair=a[k+1+4*i:k+5+4*i];ps.append((x,off+'-'+('a' if pn=='s' else pn),pair))
   S[t]=(ws,gl.strip().split(';')[0],ps)
   for w in ws:M[p,w].add(t)
  if p in exc:
   for line in z.read('wordnet/'+name+'.exc').decode().splitlines():
    a=line.split();exc[p][a[0]].update(a[1:])
 return S,M,exc

def variants(w,p,exc):
 r={w}|exc[p].get(w,set())
 sut=[('s',''),('ses','s'),('ves','f'),('xes','x'),('zes','z'),('ches','ch'),('shes','sh'),('men','man'),('ies','y')] if p=='n' else [('s',''),('ies','y'),('es','e'),('es',''),('ed','e'),('ed',''),('ing','e'),('ing','')]
 for a,b in sut:
  if w.endswith(a) and len(w)>len(a):r.add(w[:-len(a)]+b)
 return r

def lookup(phrase,p,M,exc):
 words=re.findall(r"[a-z][a-z'-]*",phrase.lower())
 while words and words[0] in ('a','an','the','any','one','some','to'):words.pop(0)
 if not words:return []
 for n in range(min(5,len(words)),0,-1):
  parts=words[:n];idx=-1 if p=='n' else 0;found=set();w=parts[idx]
  for v in variants(w,p,exc):
   q=parts[:];q[idx]=v;found|=M[p,' '.join(q)]
  if found:return [(s,' '.join(parts)) for s in sorted(found)]
 return []

PATTERNS=[('a','n',r'^(?:of|relating to|pertaining to|characteristic of|associated with|connected with|belonging to|involving|concerning|having to do with) (?:or (?:relating|pertaining|belonging) to )?(?:or characteristic of )?(?:or resembling )?(.+)'),('a','n',r'^(?:of or relating to|of or pertaining to|relating to or involving|of or associated with) (.+)'),('n','v',r'^the (?:act|action|process|practice|activity|state|habit|operation|art|science) of (.+)'),('n','v',r'^(?:a |an )?(?:person|one|someone|worker|individual|people) (?:who|that) (.+)'),('n','n',r'^(?:a |an |the )?(?:study|science|branch|treatment|disease|inflammation|disorder|removal|surgical removal|examination|specialist|expert|student|condition|part) of (.+)'),('v','n',r'^(?:provide|supply|cover|fill|equip|furnish|treat) (?:someone |something )?with (.+)')]

def generate(wn):
 start=time.monotonic();S,M,exc=parse_wn(wn);R=collections.defaultdict(set)
 for src,(ws,gl,ps) in S.items():
  for rel,t,pair in ps:
   if rel=='+' and pair!='0000' and t[-1] in 'nv' and t in S:
    j=int(pair[:2],16)-1
    if 0<=j<len(ws): R['lexical_derivation'].add((t,ws[j],src,pair))
  for pp,tpos,pattern in PATTERNS:
   if src[-1]!=pp:continue
   mm=re.match(pattern,gl,re.I)
   if mm:
    for t,phrase in lookup(mm.group(1),tpos,M,exc):
     if t!=src:
      for w in ws:R['gloss_'+pp+tpos].add((t,w,src,phrase))
 out={k:sorted(v) for k,v in sorted(R.items())};print('generation secs',round(time.monotonic()-start,3),'counts',[(k,len(v),len({x[0] for x in v})) for k,v in out.items()]);return out,S

def evaluate(db,R,extension,base):
 c=sqlite3.connect('file:'+str(db)+'?mode=ro',uri=True);gold={f:set(json.loads(g)) for f,g in c.execute('select family,gold_targets from candidate_selector_reference_holdout')};orig={f for f,v in gold.items() if v};roots=dict(c.execute('select native_family,root from reference140_family'));W=collections.defaultdict(set)
 for f,word in c.execute("select native_family,word from reference140_member where lang='en' and source_role in ('representative','member')"):W[unicodedata.normalize('NFC',word).lower()].add(f)
 for f,root,m,t,refs,ds in json.load(open(extension)):assert not gold[f];gold[f].add(t)
 prev=set(json.load(open(base))['witnesses']);assert len(prev)==48 and len(orig&prev)==35
 stats={};allm={}
 for k,v in sorted(R.items()):
  mm={}
  for t,w,s,det in v:
   for f in W[w]:
    if t in gold.get(f,set()): mm.setdefault(f,(t,w,s,det))
  stats[k]={'matched':len(mm),'original_matched':len(orig&mm.keys()),'novel':len(set(mm)-prev),'original_novel':len(orig&mm.keys()-prev),'witnesses':mm};allm.update(mm)
 summary={'base_original':len(orig&prev),'base_extended':len(prev),'coded_original':len(orig),'coded_extended':sum(bool(v) for v in gold.values()),'union_original':len(orig&(prev|set(allm))),'union_extended':len(prev|set(allm)),'delta_original':len(orig&allm.keys()-prev),'delta_extended':len(set(allm)-prev),'delta_witnesses':{roots[f]:allm[f] for f in sorted(set(allm)-prev)},'stats':stats};print(json.dumps({k:v for k,v in summary.items() if k!='stats'},ensure_ascii=False));return summary

def main():
 p=argparse.ArgumentParser();p.add_argument('--sources',required=True);p.add_argument('--out',required=True);args=p.parse_args();d=pathlib.Path(args.sources);o=pathlib.Path(args.out);R,S=generate(d/'wordnet.zip');o.mkdir(parents=True,exist_ok=True)
 packed=gzip.compress(json.dumps(R,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode(),mtime=0);(o/'blind-pool.local.json.gz').write_bytes(packed);print('generation sha256',hashlib.sha256(packed).hexdigest());result=evaluate(d/'recovered-r78-final.sqlite',R,d/'r79-frozen-holdout-extension.json',d/'r79-extended-benchmark.json');(o/'benchmark.json').write_text(json.dumps(result,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n')
 rng=random.Random(72);samples={}
 for k,rows in R.items():
  samples[k]=[{'route':x,'target_words':S[x[0]][0],'target_gloss':S[x[0]][1],'source_gloss':S[x[2]][1],'source_words':S[x[2]][0]} for x in rng.sample(rows,min(20,len(rows)))]
 (o/'precision-sample.private.json').write_text(json.dumps(samples,ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':main()
