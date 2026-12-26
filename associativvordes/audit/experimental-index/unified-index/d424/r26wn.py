exec(open('/tmp/r26.py').read().split('stage,ct=advance')[0])
# Only for source scoped English senses, not unscoped matches on a word.
z=zipfile.ZipFile(A/'wordnet.zip')
K={}
for b in z.open('wordnet/index.sense'):
 k,off,*other=b.decode().split();K[k]=off+'-'+{'1':'n','2':'v','3':'a','4':'r','5':'a'}[k.split('%')[1][0]]
V={};W={};L=collections.defaultdict(set)
for typ,po in [('adv','R'),('adj','A'),('noun','N'),('verb','V')]:
 for b in z.open('wordnet/data.'+typ):
  if not b[:1].isdigit():continue
  x,_,g=b.decode().strip().partition(' | ');v=x.split();n=int(v[3],16);sn=v[0]+'-'+('a' if v[2]=='s' else v[2]);words=[v[4+2*i].split('(')[0] for i in range(n)];j=4+n*2;rels=[]
  for k in range(int(v[j])):
   sym,off,pos,ij=v[j+1+4*k:j+5+4*k];rels.append((sym,off+'-'+('a' if pos=='s' else pos),int(ij[:2],16),int(ij[2:],16)))
  W[sn]=(words,g.split('; "')[0],rels)
  for w in words:L[w,po].add(sn)
def anchored(s):
 if 'wn' in s:return s['wn']
 if s['key'].startswith('r22:'):return K.get(s['scope'])
 if s['key'].startswith('r25:'):return o.execute('select child_PWN30 from derivative_context_reading_r25 where id=?',(s['key'][4:],)).fetchone()[0]
 return None
def fixed(seeds,seen):
 out={}
 for s in seeds:
  if s['l']!='en':continue
  ps=anchored(s)
  if not ps:continue
  for path,p in s['ad']:
   for co,w,cp,pa,pp in P[path,p]:
    if s['w']!=pa or pp!=s['pos'] or w in s['visited'] or (s['l'],s['fam'],w) in seen or norm(s['ret']) not in norm(w):continue
    if d.execute('select 1 from record_path where family=? and language=? and word=?',(s['fam'],s['l'],w)).fetchone():continue
    for cs in sorted(L[w,cp]):
     for sy,to,j,h in W[cs][2]:
      if to!=ps or sy not in ('+','!','@','@i','\\','&'):continue
      if (j or h) and not(j and h and W[cs][0][j-1]==w and W[to][0][h-1]==pa):continue
      key=s['key'],cs,sy,w
      if key not in out:out[key]=dict(seed=s['key'],parent=pa,l='en',fam=s['fam'],child=w,pos=cp,scope=s['scope'],gloss=W[cs][1],rid='PWN30:'+cs+':'+w,ret=s['ret'],base=s['base'],visited=s['visited']+[w],wn=cs,parent_wn=ps,ptr=sy,ad=[])
      adr=path,co,p
      if adr not in out[key]['ad']:out[key]['ad'].append(adr)
 return list(out.values())
if __name__=='__main__':
 stage,ct=advance(S,seen0);a=fixed(S,seen0);print('wn',len(a))
 for i,x in enumerate(a):print(i,x['parent'],W[x['parent_wn']][1][:100],'->',x['child'],x['gloss'],x['rid'])
 for i,x in enumerate(stage):
  if x['l']=='en':
   print('GLEMM',i,x['child'],[(sn,W[sn][1][:73]) for sn in sorted(L[x['child'],x['pos']])])
