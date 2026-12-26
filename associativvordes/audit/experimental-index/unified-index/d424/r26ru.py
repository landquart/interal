from r26wn import *
import xml.etree.ElementTree as E
u={}
for e in E.parse('/tmp/r22-ru.xml').getroot():
 i=e.get('id');u[i]={a.get('name').lower():a.get('id') for a in e.findall('derived_from/sense') if a.get('name')}
# Exclude any spelling with multiple possible destination readings in this connection, rather than silently choosing one.
for e in E.parse('/tmp/r22-ru.xml').getroot():
 i=e.get('id');lis=collections.Counter(a.get('name').lower() for a in e.findall('derived_from/sense') if a.get('name'))
 for w,n in lis.items():
  if n>1:u[i].pop(w,None)
def ru_edges(seeds,seen):
 ans={}
 for s in seeds:
  if s['l']!='ru':continue
  rid=s.get('ruwn') or (s['scope'] if s['key'].startswith('r22:ru:') else None)
  if rid not in u:continue
  for path,p in s['ad']:
   for co,w,cp,pa,pp in P[path,p]:
    if pa!=s['w'] or pp!=s['pos'] or w in s['visited'] or ('ru',s['fam'],w) in seen or norm(s['ret']) not in norm(w) or d.execute('select 1 from record_path where family=? and language=? and word=?',(s['fam'],'ru',w)).fetchone():continue
    if w not in u[rid]:continue
    ci=u[rid][w]
    if ci.split('-')[1]!=cp:continue
    k=s['key'],ci
    x=ans.setdefault(k,dict(seed=s['key'],parent=pa,l='ru',fam=s['fam'],child=w,pos=cp,scope=rid,gloss=ci,rid='RuWordNet2021:'+ci,ret=s['ret'],base=s['base'],visited=s['visited']+[w],ruwn=ci,parent_ruwn=rid,ptr='scoped_RuWordNet_derived_from_formal_direction_separate',ad=[]))
    if (path,co,p) not in x['ad']:x['ad'].append((path,co,p))
 return list(ans.values())
if __name__=='__main__':
 res=ru_edges(S,seen0);print([(x['parent'],x['child'],x['parent_ruwn'],x['ruwn']) for x in res])
