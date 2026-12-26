from r26wn import *
Kdir=Path('/workspace/scratch/61b362d85208/interal641/kaikki');r0,_=advance(S,seen0);a0=fixed(S,seen0);words=collections.defaultdict(set)
for t in r0+a0:words[t['l']].add(t['child'])
for l in words:
 for q in list(words[l]):
  # Candidate words small; use only the fixed headword field, not full dictionary content downstream.
  pass
 rx=re.compile(rb'"word"\s*:\s*"([^"\\]*)"');wb={w.encode() for w in words[l]};res=[]
 for ln,b in enumerate(gzip.open(Kdir/(l+'.gz')),1):
  if not any(w in wb for w in rx.findall(b)):continue
  x=json.loads(b);w=x['word']
  if x.get('lang_code')==l and w in words[l]:
   for t in x.get('senses',[]):
    if t.get('id') and t.get('glosses') and not t.get('form_of') and not t.get('alt_of') and not set(t.get('tags',[]))&{'obsolete','archaic','form-of'}:res.append([w,x.get('pos'),t['id'],t['glosses'][-1],ln])
 json.dump(res,open('/tmp/r26-heads-'+l+'.json','w'),ensure_ascii=False)
 print(l,len(res),flush=True)
