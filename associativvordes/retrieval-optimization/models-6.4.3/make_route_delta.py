#!/usr/bin/env python3
"""Reviewed historical anchors and direct-base suffixes, followed by exact graph closure.
All decisions are specific to pinned sources, family, language and sense.
"""
import argparse,collections,json,sys
from pathlib import Path
from propagate_confirmed_suffix_models import check,canon,digest,dbread,gzrows,write,exact_suffix,LOCKS,BASE_SHA,FREQUENCY_SHA
INDEX='2a7f0d568a234b7088e7cbb91416d7bdbc6dd5f70a11c3669bcb7288633cc1e6'
QUEUE='5d1c12a049493ab5caa3f4f9ef720624b06400f34c196220ba43a2acaee31bff'
LEADS='cbc5093050372ca6d15288811bf61f1b77ffa4700c8db84b06a87095d62bc6db'
OPEN='1ee1898844fc8ba4f16047d70240075f6aea3493042e423a40a4db6fe7405a8f'
# Each listed group has an explicit local formation in the frozen 6.4.2 evidence.
# External editorial checks are supplementary (not byte-pinned editions).
# No model inference from the ending alone. Hold historically ambiguous branches.
ROOT_RULES={
 ('curr','correr','-dera','corredera'):('-dero','deverbal_instrument_place', 'currere','DLE corredero/corredera: derivation from correr with -dero; feminine form in the same headword.'),
 ('curr','correr','-miento','corrimiento'):('-miento','deverbal_action','currere','DLE corrimiento: action/result of correr; exact suffix in frozen packet.'),
 ('curr','correr','-dura','corredura'):('-dura','deverbal_action','currere','DLE corredura: derived from correr; exact suffix in frozen packet.'),
 ('nasc','nacer','-miento','nacimiento'):('-miento','deverbal_action','nascere','DLE nacimiento: act of nacer; exact suffix in frozen packet.'),
 ('viv','vivir','-dor','vividor'):('-dor','deverbal_agent','vivere','DLE vividor: personal characteristic of living; exact suffix in frozen packet.'),
 ('manu','mano','-ada','manada'):('-ada','denominal_collective','manus','DLE manada: derived from mano with -ada.'),
 ('manu','mano','-azo','manazo'):('-azo','denominal_blow','manus','DLE manazo: blow with hand; exact suffix in frozen packet.'),
 ('mod','modo','-ismo','modismo'):('-ismo','denominal_characteristic','modus','DLE modismo: derived from modo with -ismo.'),
 ('labor','labor','-al','laboral'):('-al','denominal_relation','labor','DLE laboral: derived from labor with -al.'),
 ('pur','puro','-mente','puramente'):('-mente','adverbial_manner','purus','DLE puro from purus; exact adverb formation in frozen packet.'),
 ('liber','libre','-mente','libremente'):('-mente','adverbial_manner','liber','DLE libre from liber; exact adverb formation in frozen packet.'),
 ('cert','cierto','-mente','ciertamente'):('-mente','adverbial_manner','certus','DLE cierto from certus; exact adverb formation in frozen packet.'),
 ('san','sano','-mente','sanamente'):('-mente','adverbial_manner','sanus','DLE sano from sanus; exact adverb formation in frozen packet.'),
 ('neg','negar','-miento','negamiento'):('-miento','deverbal_action','negare','DLE negamiento: action/result of negar; exact suffix in frozen packet.'),
}
# Exact archived readings reviewed against original documentary chains and editorial sources.
# 8575 pacificazione is deliberately held because archived gloss/POS does not match editorial head.
LATIN_REVIEW={3368:('https://dle.rae.es/curable','DLE: Latin curabilis'),1324:('https://dle.rae.es/modificar','DLE: Latin modificare'),1338:('https://dle.rae.es/purificar','DLE: Latin purificare'),1339:('https://dle.rae.es/purificación','DLE: Latin purificatio'),1275:('https://www.cnrtl.fr/definition/magnification','Native article and DMF/FEW magnificatio; Académie magnifier from magnificare'),4311:('https://dle.rae.es/flexibilidad','DLE: quality of flexible; pinned historical flexibilis route'),5312:('https://www.treccani.it/vocabolario/ereditario/','Treccani: hereditarius; existing national component -itas'),6039:('https://dle.rae.es/liberación','DLE: Latin liberatio'),6967:('https://dle.rae.es/memorable','DLE: Latin memorabilis'),931:('https://www.cnrtl.fr/definition/mortification','TLFi: Latin mortificatio'),9685:('https://www.treccani.it/vocabolario/purificare/','Treccani: Latin purificare'),9686:('https://www.treccani.it/vocabolario/purificazione/','Treccani: Latin purificatio'),10207:('https://www.treccani.it/vocabolario/salvatore/','Treccani: salvator from salvare, adjective that saves; resolves erroneous direction in native article'),10671:('https://dle.rae.es/significar','DLE: Latin significare'),10685:('https://www.treccani.it/vocabolario/significato/','Treccani confirms sense; Latin significatus chain established by pinned sources'),10693:('https://www.treccani.it/vocabolario/significativo/','Treccani: Latin significativus'),11007:('https://dle.rae.es/espectáculo','DLE: Latin spectaculum'),11022:('https://www.treccani.it/vocabolario/spettacolo/','Treccani: Latin spectaculum')}
def run(a):
 for p,h in [(a.index,INDEX),(a.base,BASE_SHA),(a.queue,QUEUE),(a.leads,LEADS),(a.open,OPEN)]:check(p,h)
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
 for r,routes in json.loads(a.leads.read_text()):
  i=r['id'];n=int(i.split(':')[-1]);assert r==q[i]
  if n not in LATIN_REVIEW:holds.append(dict(id=i,reason='archived_reading_not_editorially_matched'));continue
  assert len(routes)==1
  mid,opts,donors,path,article,slot=routes[0];assert all(k[1][1].split(':latin-pivot:')[1]==mid.split(':latin-pivot:')[1] for k in opts)
  for key,(pid,pm,pc) in opts:
   assert bound[pid]['documented_model']==pm and bound[pid]['documented_first_component']==pc and bound[pid]['family']==r['family']
   assert any(h['entry'] and (h['word'] or h['stated_parent_keys']) for h in path)
  cs=components.get(mid) or {k[1][2] for k in opts}
  assert len(cs)==1,(i,cs)
  comp=next(iter(cs));url,note=LATIN_REVIEW[n]
  admit(i,mid,comp,'reviewed_cross_language_classical_anchor',historical_anchor_options=opts,latin_donors=donors,latin_path=path,source_article=article,source_slot=slot,editorial_check=dict(url=url,note=note,date='2026-12-06'),leads_sha256=LEADS)
 ev={r['id']:r for r in gzrows(a.source/'stage642-intake-followup-evidence.jsonl.gz')};ds={r['id']:r for r in gzrows(a.source/'stage642-intake-followup-decisions.jsonl.gz')}
 for x in gzrows(a.source/'stage642-intake-followup-memberships.jsonl.gz'):
  i=x['id'];v=q.get(i)
  if not v or i in bound or i in protected or x['language']!='es' or len(x['evidence_ids'])!=1:continue
  if x!=ids[i]:
   keys=('id','family','language','word','lexeme_id','sense_id','pos','decision_id','source_loci','evidence_ids','production');assert all(x.get(k)==ids[i].get(k) for k in keys)
  d=ds[x['decision_id']];assert d['status']=='admitted_experimental' and d['membership_id']==i and d['evidence_ids']==x['evidence_ids']
  e=ev[x['evidence_ids'][0]];r=e['record'];p=r.get('prior_confirmed_specific_correspondence') or {};sf=exact_suffix(r,p.get('word',''),x['word']);rule=ROOT_RULES.get((x['family'].split(':')[-1],p.get('word'),sf,x['word']))
  if not rule or p.get('status')!='base_classification_only' or p['id'] in protected:continue
  assert (e['family'],e['language'],e['word'])==(v['family'],v['language'],v['word']);assert r['source_locus'] in x['source_loci'] and x['gloss'] in r['glosses'] and x['pos']==r['candidate_route']['pos']
  parent=b.execute('select family,language,word,lexeme_id,sense_id,role,model_id,status,payload from archival_diagnostic where id=?',(p['id'],)).fetchone();assert parent==(x['family'],'es',p['word'],p['lexeme_id'],p['sense_id'],'base',None,'base_classification_only',p['payload'])
  comp,kind,lat,note=rule;mid='stage643:model:'+v['family'].split(':')[-1]+':es:native-suffix:'+kind+':'+comp
  admit(i,mid,comp,'reviewed_direct_base_first_suffix',base_membership=p,source_locus=r['source_locus'],exact_documentary_record=e,original_confirmed_membership=x,documented_suffix=sf,editorial_check=dict(base_url='https://dle.rae.es/'+p['word'],derivative_url='https://dle.rae.es/'+x['word'],base_latin=lat,note=note,date='2026-12-06'))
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
 a.out.mkdir(exist_ok=False,parents=True);write(a.out/'route-delta.jsonl.gz',[new[k] for k in sorted(new)]);write(a.out/'open-graph.jsonl.gz',[dict(id=i,edges=edges[i]) for i in sorted(set(edges)-set(bound))]);receipt=dict(new_bindings=len(new),new_models=len(models)-c.execute('select count(*) from model').fetchone()[0],stats=dict(stats),rounds=rounds,holds=holds,delta_sha256=digest(a.out/'route-delta.jsonl.gz'),inputs=dict(index=INDEX,queue=QUEUE,leads=LEADS,graph=OPEN),membership_changes=0,frequency_transfers=0,protected_changes=0)
 (a.out/'receipt.json').write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n');print(json.dumps(receipt,indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for k in ('index','base','queue','leads','open','source','out'):p.add_argument('--'+k,type=Path,required=True)
 run(p.parse_args())
