"""Enumerate national descendants in pinned EtymDB for the named Latin autumnus source; breadth for review, not proof by absence."""
import collections,json,hashlib
from r18_public_native_screen import HERE,sha
from r19_named_donor_screen import ET
def build(out):
 for n,h in ET.items():assert sha(HERE/n)==h
 terms={}
 for raw in open(HERE/'etymdb_values.csv'):
  row=raw.rstrip('\n').split('\t',4)
  if len(row)<4:continue
  try:i=int(row[0])
  except ValueError:continue
  terms[i]=(row[1],row[3],row[4] if len(row)>4 else '')
 assert terms[3932][:2]==('la','autumnus') and terms[3932][2]=='autumn'
 parents={}
 for line in open(HERE/'etymdb_links_index.csv'):
  a=line.split('\t');k=int(a[0]);v=[]
  for t in a[1:]:
   try:n=int(t)
   except ValueError:continue
   if n in terms:v.append(n)
  parents[k]=v
 E=collections.defaultdict(list)
 for line,raw in enumerate(open(HERE/'etymdb_links_info.csv'),1):
  typ,c,p=raw.strip().split('\t');c,p=int(c),int(p)
  if typ not in ('bor','inh','der','der(p)','der(s)','cmpd+bor','cmpd'):continue
  if c not in terms:continue
  for parent in ([p] if p>=0 else parents.get(p,[])):
   if parent!=c:E[parent].append((c,line))
 L={'en','de','fr','es','it','ru'}
 reg={}
 for seed in [3932]:
  seen={seed:[]};q=collections.deque([seed])
  while q:
   n=q.popleft()
   for c,line in E.get(n,[]):
    if c not in seen:seen[c]=seen[n]+[line];q.append(c)
  rows=[(n,terms[n][0],terms[n][1],seen[n]) for n in sorted(seen) if terms[n][0] in L]
  reg[seed]=rows;print(seed,len(seen),len(rows),collections.Counter(x[1] for x in rows))
 open(out,'w').write(json.dumps(reg,ensure_ascii=False,sort_keys=True));return terms
if __name__=='__main__':build('r25-autumn-trace.local.json')
