import os,sys,hashlib,time,json,pathlib,collections,re,resource,difflib
import torch,stanza
from stanza.models.common.doc import Document
p=pathlib.Path(__file__).parent
modelroot=pathlib.Path(os.environ.get('FR_STANZA_DIR',p/'stanza-models'))
tokenizer=os.environ.get('FR_STANZA_TOKENIZER','combined_nocharlm')
torch.set_num_threads(2);torch.set_num_interop_threads(1)
def read(q):
 frames=collections.defaultdict(list)
 for b in re.split(r'\n\s*\n',q.read_text().strip()):
  lines=b.splitlines(); rows=[l.split('\t') for l in lines if l and not l.startswith('#')]
  ws=[r for r in rows if r[0].isdigit()]
  if not ws: continue
  sid=next((l.split(' = ',1)[1] for l in lines if l.startswith('# sent_id = ')),str(len(frames)))
  natural=next((l.split(' = ',1)[1] for l in lines if l.startswith('# text = ')),None)
  rid={int(r[0]):r for r in ws}; group={int(r[0].split('-')[0]):r for r in rows if '-' in r[0]}; skip=0; raw=''; ti=0; keys={}; tok=set()
  for i,r in rid.items():
   if i<=skip: continue
   h=group.get(i,r); end=int(h[0].split('-')[-1]); skip=end
   z=len(h[1]); tok.add((ti,ti+z)); raw+=h[1]+('' if 'SpaceAfter=No' in h[9] else ' ')
   for j in range(i,end+1): keys[(ti,ti+z,j-i,rid[j][1])]=rid[j]
   ti+=z
  raw=raw.rstrip(); raw=natural if natural and ''.join(natural.split())==''.join(raw.split()) else raw
  band=0 if len(ws)<=12 else 1 if len(ws)<=25 else 2
  frames[band].append((hashlib.sha256((q.stem+'|'+sid).encode()).hexdigest(),ws,raw,tok,keys))
 return [d for v in frames.values() for d in sorted(v,key=lambda a:a[0])[:25]]
def scores(rows, guesses):
 out=collections.Counter()
 for gold,pred in zip(rows,guesses):
  for key,r in gold.items():
   if r[3] in ('PUNCT','SYM','_'):continue
   a=pred.get(key,('_','_')); out['N']+=1;out['aligned']+=key in pred
   if r[2]!='_':
    out['L_N']+=1;out['L']+=a[0]==r[2];out['joint']+=a==tuple(r[2:4])
   out['P']+=a[1]==r[3]
 return dict(out)
def build(pos, fixed):
 kwargs=dict(lang='fr',dir=str(modelroot),package=None,processors={'tokenize':tokenizer,'mwt':'combined','pos':pos,'lemma':'combined_nocharlm'},download_method=None,use_gpu=False,tokenize_pretokenized=fixed,tokenize_no_ssplit=True,verbose=False)
 if fixed: kwargs['processors'].pop('mwt')
 return stanza.Pipeline(**kwargs)
def paired(gs,a,b):
 out=collections.Counter()
 for g,x,y in zip(gs,a,b):
  for k,r in g.items():
   if r[3] in ('PUNCT','SYM','_'):continue
   old=x.get(k,('_','_')); new=y.get(k,('_','_'))
   for i,n in enumerate('LP'):
    if r[2+i]=='_' or (old[i]==r[2+i])==(new[i]==r[2+i]):continue
    out[n+('_fix' if new[i]==r[2+i] else '_reg')]+=1
 return dict(out)
def run():
 files={q.stem:read(q) for q in sorted((p/'gold').glob('*.conllu'))}
 selected=os.environ.get('FR_GOLD_FILTER')
 if selected: files={k:v for k,v in files.items() if k in selected.split(',')}
 result={}; mem={}; configuration={}
 for fixed in ([False] if '--raw' in sys.argv else [True] if '--fixed' in sys.argv else [True,False]):
  mode='fixed' if fixed else 'raw'; saved={}
  for pos in (['combined_nocharlm'] if '--newfast' in sys.argv else ['combined_nocharlm','combined_charlm']):
   t=time.monotonic(); pipe=build(pos,fixed); load=time.monotonic()-t
   configuration[(mode+'|'+pos)]={'load_s':load}
   for k,entries in files.items():
    gs=[]; vals=[]; bound=collections.Counter(); t=time.monotonic();cpu=time.process_time()
    if fixed:
     doc=pipe([[r[1] for r in e[1]] for e in entries])
     for e,s in zip(entries,doc.sentences,strict=True):
      gs.append(dict(enumerate(e[1]))); vals.append({i:(w.lemma,w.upos) for i,w in enumerate(s.words) if i<len(e[1]) and w.text==e[1][i][1]})
    else:
     docs=[pipe.processors['tokenize'].process(Document([],text=e[2])) for e in entries]
     for processor in ('mwt','pos','lemma'):
      docs=pipe.processors[processor].bulk_process(docs)
     for e,d in zip(entries,docs,strict=True):
      raw=e[2]; pref=[0]
      for c in raw:pref.append(pref[-1]+(not c.isspace()))
      got={};bt=set()
      for s in d.sentences:
       for token in s.tokens:
        if token.start_char is None or token.end_char is None:continue
        a,b=pref[token.start_char],pref[token.end_char]
        bt.add((a,b))
        for i,w in enumerate(token.words):got[(a,b,i,w.text)]=(w.lemma,w.upos)
      bound.update(tp=len(e[3]&bt),gold=len(e[3]),pred=len(bt))
      gs.append(e[4]);vals.append(got)
    elapsed=time.monotonic()-t; answer=scores(gs,vals)
    if bound: answer.update(bound);answer['boundary_f1']=2*bound['tp']/(bound['gold']+bound['pred'])
    answer.update(wall_s=elapsed,cpu_s=time.process_time()-cpu,sentences=len(entries))
    if k not in saved: saved[k]=vals
    else: answer['paired']=paired(gs,saved[k],vals)
    result.setdefault(k,{}).setdefault(mode,{})[pos]=answer
    print(k,mode,pos,answer,flush=True)
   del pipe
 out=dict(versions={'stanza':stanza.__version__,'torch':torch.__version__},result=result,models=configuration,rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
 (p/('result-v115.json' if '--newfast' in sys.argv else 'result-raw.json' if '--raw' in sys.argv else 'result-fixed.json' if '--fixed' in sys.argv else 'result.json')).write_text(json.dumps(out,indent=2,sort_keys=True)+'\n')
if __name__=='__main__':run()
