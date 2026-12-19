from data import *
from collections import Counter,defaultdict
import difflib,csv,unicodedata as ud
def norm(x):return ud.normalize('NFC',x).lower().replace('’',"'")
def read(m,k):return json.load(open(f'out/{m}.{k}.json'))
def tokens(b):
 return [r[:4] for r in (s.split('\t') for s in b.splitlines()) if r[0].isdigit()]
models='stanza_nocharlm stanza_charlm spacy freeling'.split()
tags=dict(zip('PNDJSAVR','ADP NOUN DET ADJ SCONJ AUX VERB ADV'.split()))
def table(p,h):
 w=csv.writer(open(p+'.tsv','w'),delimiter='\t',lineterminator='\n');w.writerow(h.split());return w.writerow
if __name__=='__main__':
 write=table('scores','model data group n matched lemmas upos joint lemma_pct upos_pct joint_pct')
 web=table('web','model id form expected upos lemma_pred upos_pred')
 err=table('errors','model data sentence i word gold_lemma gold_pos lemma pos')
 speed=table('speed','model words seconds words_per_second')
 for m in models:
  if not Path('out/'+m+'.Ancora.json').exists():continue
  sec=0 if m=='freeling' else float(next(l for l in open(('free' if m=='freeling' else m)+'.log') if l.startswith(m+' timing')).split()[-1])
  if m=='freeling':
   import statistics
   a=open('fs.log').readlines()
   assert len(a)==4
   sec=statistics.median(float(x.split()[1]) for x in a[1:])
  count=sum(len(re.findall(r'[^\W\d_]+',x)) for x in texts('timing'))
  speed([m,count,sec,round(count/sec)])
  stats=defaultdict(Counter)
  def add(db,k,l,t,p,q):
   c=stats[db,k];c.update(n=1,match=int(bool(p)),l=int(l==p),t=int(t==q),joint=int((l,t)==(p,q)))
  for db in dbs[2:]:
   for j,(b,pred) in enumerate(zip(blocks(db),read(m,db),strict=True)):
    g=tokens(b)
    seq=difflib.SequenceMatcher(None,[norm(r[1]) for r in g],[norm(r[0]) for r in pred],autojunk=False)
    aligned={x+i:y+i for x,y,n in seq.get_matching_blocks() for i in range(n)}
    for i,(_,w,l,t) in enumerate(g):
     if t in ('PUNCT','SYM') or l=='_':continue
     l=norm(l);p,q=(norm(pred[aligned[i]][1]),pred[aligned[i]][2]) if i in aligned else ('','')
     for name in (db,'all'):
      for k in ('all',t):add(name,k,l,t,p,q)
      if t in ('NOUN','ADJ','VERB','ADV'):add(name,'lex',l,t,p,q)
     if (l,t)!=(p,q):err([m,db,j,i,w,l,t,p,q])
  for line,x,pred in zip(open('domain.jsonl'),open('gold.txt').read().split(),read(m,'domain'),strict=True):
   id,s,a,w=json.loads(line);l=x[:-1];t=tags[x[-1]]
   occurrences=[r for r in pred if norm(r[0])==w]
   idx=len(re.findall(r'\b'+w+r'\b',s[:a].lower()))
   p,q=(norm(occurrences[idx][1]),occurrences[idx][2]) if idx<len(occurrences) else ('','')
   web([m,id,w,l,t,p,q]);add('web','all',l,t,p,q)
  for (db,k),c in sorted(stats.items()):
   write([m,db,k,*[c[a] for a in ('n','match','l','t','joint')],*[round(100*c[a]/c['n'],4) for a in ('l','t','joint')]])
