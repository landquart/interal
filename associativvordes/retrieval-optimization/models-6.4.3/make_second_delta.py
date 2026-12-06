#!/usr/bin/env python3
"""Reviewed historical anchors and direct-base suffixes, followed by exact graph closure.
All decisions are specific to pinned sources, family, language and sense.
"""
import argparse,collections,json,sys
from pathlib import Path
from propagate_confirmed_suffix_models import check,canon,digest,dbread,gzrows,write,exact_suffix,LOCKS,BASE_SHA,FREQUENCY_SHA
INDEX='aa3e56048259a679c525a14248d2a84f4aa907562e1f3b998147f8baf885adeb'
QUEUE='6627f07ba333a6851881144c7f3e696f959421de637c836f00f1d034cef09f1f'
LEADS='2a407e4ffd44ad938e94781b0749098c7728f8a9a63ffbfffa79f61ad94d68fb'
OPEN='45f11a1aadc5b724cecb3647ed6e5d7a3a3e4adbcabea44ea927400c45c86db6'
CITED='85a747ca68d70c874e1588973c46a6ba357bba8e7e5bd500b14ad432aa72a81f'
# Manually reviewed precise readings, not a suffix heuristic. All other leads held.
REVIEW={3058:('https://dle.rae.es/corpulencia','corpulentia; quality of corpulento'),3744:('https://www.treccani.it/vocabolario/giudizio/','iudicium from iudex; legal decision'),1373:('https://www.treccani.it/vocabolario/significato/','significatus, meaning'),1375:('https://www.treccani.it/vocabolario/significativo/','significativus'),5768:('https://dle.rae.es/jurídico','iuridicus'),5788:('https://www.treccani.it/vocabolario/giuridico/','iuridicus'),7009:('https://dle.rae.es/mensurable','mensura branch'),7649:('https://www.cnrtl.fr/etymologie/mod%C3%A9ration','moderatio from moderari'),7677:('https://www.treccani.it/vocabolario/moderazione/','moderatio'),8047:('https://dle.rae.es/navegable','navigabilis from navigare'),8341:('https://www.treccani.it/vocabolario/numeroso/','numerosus'),8510:('https://www.cnrtl.fr/etymologie/ordination','ordinatio from ordinare'),10787:('https://www.cnrtl.fr/etymologie/soliloque','soliloquium'),11182:('https://dle.rae.es/estabilidad','stabilitas'),10103:('https://www.treccani.it/vocabolario/rottura/','ruptura from rumpere; rupture'),10680:('https://dle.rae.es/significativo','significativus; expressive'),10992:('https://www.cnrtl.fr/etymologie/spectacle','spectaculum; spectacle')}
def run(a):
 for p,h in [(a.index,INDEX),(a.base,BASE_SHA),(a.queue,QUEUE),(a.leads,LEADS),(a.cited,CITED),(a.open,OPEN)]:check(p,h)
 for n,h in LOCKS.items():check(a.source/n,h)
 c=dbread(a.index);b=dbread(a.base);q={r['id']:r for r in gzrows(a.queue)};protected={i for i, in c.execute('select id from residual')};ids={i:json.loads(p) for i,p in c.execute('select id,payload from intake_identity')};bound={i:dict(id=i,lexeme=lex,sense=s,family=f,language=l,word=w,documented_model=mid,documented_first_component=json.loads(p)['documented_first_component']) for i,lex,s,f,l,w,mid,p in c.execute('select m.id,m.lexeme_id,m.sense_id,m.family,m.language,l.word,b.model_id,m.payload from membership m join lexical_identity l on l.id=m.lexeme_id join binding b on b.membership_id=m.id')};models={i:(f,l) for i,f,l in c.execute('select id,family,language from model')};components=collections.defaultdict(set)
 for r in bound.values():components[r['documented_model']].add(r['documented_first_component'])
 new={};stats=collections.Counter();holds=[]
 def admit(i,mid,comp,typ,**proof):
  r=q[i];assert i not in protected and i not in bound and not r['protected'] and r['authority']!='owner_model_pending'
  assert b.execute('select kind from query_metadata where id=?',(r['family'].replace(':family:',':element:'),)).fetchone()==('root',)
  if i in ids:x=ids[i];lex,s,f,l,w=(x[k] for k in ('lexeme_id','sense_id','family','language','word'))
  else:lex,s,f,l,w=b.execute('select lexeme_id,sense_id,family,language,word from archival_diagnostic where id=?',(i,)).fetchone()
  assert (lex,f,l,w)==(r['lexeme'],r['family'],r['language'],r['word'])
  assert models.get(mid,(f,l))==(f,l)
  if mid in components and comp not in components[mid]:raise ValueError('component drift '+mid)
  # For newly allocated national model, reject same documented formative under a different key.
  if mid not in models and any(comp in v and models[k]==(f,l) for k,v in components.items()):raise ValueError('duplicate component '+mid)
  models[mid]=(f,l);components[mid].add(comp)
  prof=c.execute('select language,word,F_lower,F_upper from ipm_lexeme where id=?',(lex,)).fetchone();assert prof[:2]==(l,w)
  rec=dict(r,scope=i,lexeme=lex,sense=s,authority=typ,documented_model=mid,documented_first_component=comp,first_component_proven=True,development_only=True,frequency_transferred=False,membership_changed=False,frequency_F=list(prof[2:]),**proof)
  new[i]=rec;bound[i]=rec;stats[typ]+=1

 def reviewed(r,routes,source_sha,archive=None):
  i=r['id'];assert r==q[i];n=int(i.split(':')[-1])
  if n not in REVIEW:holds.append(dict(id=i,reason='unresolved_reading_or_first_component'));return
  mids={x[0] for x in routes};assert len(mids)==1
  mid=next(iter(mids));opts=[o for route in routes for o in route[1]]
  for key,(pid,pm,pc) in opts:
   assert bound[pid]['documented_model']==pm and bound[pid]['documented_first_component']==pc and bound[pid]['family']==r['family']
   assert pm.split(':latin-pivot:')[1]==mid.split(':latin-pivot:')[1],(i,key,pm,mid)
  cs=components.get(mid) or {k[1][2] for k in opts}
  if len(cs)!=1:holds.append(dict(id=i,reason='conflicting_component_labels',components=sorted(cs)));return
  url,note=REVIEW[n]
  admit(i,mid,next(iter(cs)),'reviewed_pinned_historical_anchor',historical_routes=routes,archived_source_row=archive,editorial_check=dict(url=url,note=note,date='2026-12-06'),leads_sha256=source_sha)
 for r,routes in json.loads(a.leads.read_text()):reviewed(r,routes,LEADS)
 for v in json.loads(a.cited.read_text()):
  if v['scope']['id'] in new:continue
  reviewed(v['scope'],[[x[k] for k in ('model','seeds','donors','path','article')] for x in v['routes']],CITED,v['archived_source_row'])
 # Only identical lexical identity AND head AND source article with a unique model.
 def key(x):
  return tuple(x.get(k) for k in ('lexeme_id','lexical_head_id','family','language','word','pos'))
 def article(x):
  return {tuple(loc[:4]) for loc in x.get('source_loci',[]) if isinstance(loc,list) and len(loc)==5}
 lookup=collections.defaultdict(list)
 for i,x in ids.items():
  if i in bound and i not in protected and all(key(x)) and len(article(x))==1:lookup[key(x)].append(i)
 for i,x in sorted(ids.items()):
  if i not in q or i in bound or i in protected or q[i]['authority']=='owner_model_pending' or not all(key(x)) or len(article(x))!=1:continue
  peers=[p for p in lookup[key(x)] if article(ids[p])==article(x)]
  keys={(bound[p]['documented_model'],bound[p]['documented_first_component']) for p in peers}
  if len(keys)!=1:continue
  mid,comp=next(iter(keys));admit(i,mid,comp,'exact_shared_lexical_head_article',source_identity=x,peer_identities=[ids[p] for p in peers],peer_scopes=peers)
 edges={r['id']:r['edges'] for r in gzrows(a.open)};rounds=[]
 while True:
  todo=[]
  for i,es in sorted(edges.items()):
   if i in bound or i in protected or i not in q:continue
   if len({(e['parent'],e['suffix']) for e in es})!=1:continue
   p=es[0]['parent'];pr=bound.get(p)
   if not pr or (pr['family'],pr['language'])!=(q[i]['family'],q[i]['language']) or any(e.get('parent_sense',pr['sense'])!=pr['sense'] for e in es):continue
   todo.append((i,es,p,pr))
  if not todo:break
  for i,es,p,pr in todo:admit(i,pr['documented_model'],pr['documented_first_component'],'exact_same_family_serial_graph',parent_membership_id=p,parent_lexeme_id=pr['lexeme'],parent_sense_id=pr['sense'],later_suffix=es[0]['suffix'],proof_edges=es)
  rounds.append(len(todo))
 a.out.mkdir(exist_ok=False,parents=True);write(a.out/'route-delta.jsonl.gz',[new[k] for k in sorted(new)]);write(a.out/'open-graph.jsonl.gz',[dict(id=i,edges=edges[i]) for i in sorted(set(edges)-set(bound))]);receipt=dict(new_bindings=len(new),new_models=len(models)-c.execute('select count(*) from model').fetchone()[0],stats=dict(stats),rounds=rounds,holds=holds,delta_sha256=digest(a.out/'route-delta.jsonl.gz'),inputs=dict(index=INDEX,queue=QUEUE,leads=LEADS,cited=CITED,graph=OPEN),membership_changes=0,frequency_transfers=0,protected_changes=0)
 (a.out/'receipt.json').write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n');print(json.dumps(receipt,indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for k in ('index','base','queue','leads','cited','open','source','out'):p.add_argument('--'+k,type=Path,required=True)
 run(p.parse_args())
