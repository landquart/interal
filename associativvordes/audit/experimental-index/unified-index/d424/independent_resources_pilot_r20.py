import json,csv,sqlite3,re,unicodedata,collections,hashlib
from pathlib import Path
A=Path('auxiliary/r20refs');D=sqlite3.connect('file:auxiliary/r19-final.sqlite?mode=ro',uri=True);K=collections.defaultdict(list);un=set();L={'English':'en','German':'de','French':'fr','Italian':'it','Spanish':'es','Russian':'ru'}
for i,l,w,stat in D.execute('select c.id,c.lang,k.normalized_lookup,k.disposition from candidate c join final_key_ledger k using(id)'):
 K[l,w].append(i)
 if stat=='semantics_or_form_not_demonstrated':un.add(i)
jout={};co={}
def tab(n):return csv.DictReader(open(A/n,encoding='utf-8-sig'))
for name in ('IDS','WOLD'):
 ls={r['ID']:(L[r['Name']],r.get('Default_Transcription') or r.get('Transcription') or '') for r in tab(name+'-languages.csv') if r['Name'] in L}
 params={r['ID']:r for r in tab(name+'-parameters.csv')};records=[];has=set();fcounts=collections.Counter();allrows=0
 for r in tab(name+'-forms.csv'):
  allrows+=1
  if r['Language_ID'] not in ls:continue
  l=ls[r['Language_ID']][0];fcounts[l]+=1;w=unicodedata.normalize('NFC',r['Form']);ids=K.get((l,w),[])
  if ids:
   p=params[r['Parameter_ID']];records.append(dict(id=r['ID'],keys=ids,l=l,w=w,concept=p.get('Concepticon_Gloss') or p['Name'],conceptid=p.get('Concepticon_ID'),parameter=p['Name'],source=r.get('Source'),ref=r.get('reference')))
   has.update(ids)
 exact={r['id']:r for r in records}
 bor=[]
 if name=='WOLD':
  for e in tab('WOLD-borrowings.csv'):
   if e['Target_Form_ID'] in exact and e.get('Source_relation')=='immediate' and e.get('Source_certain')=='yes' and e.get('Source_word') and e.get('Source_languoid'):
    bor.append(dict(target=e['Target_Form_ID'],source_lang=e['Source_languoid'],source_word=e['Source_word'],source_meaning=e.get('Source_meaning'),pointer=e['ID']))
 jout[name]={'records':records,'borrow':bor};co[name]=dict(controls=dict(fcounts),allrows=allrows,matched_keys=len(has),remaining=len(has&un),exact_form_concept_records=len(records),qualified_loans=len(bor))
 print(name,co[name],flush=True)
 for r in records:
  if un.intersection(r['keys']):print('OPEN',name,r['keys'],r['w'],r['parameter'],r['concept'])
s=(A/'WFL.sql').read_text(encoding='utf-8');rx=re.compile(r"\(((?:[^()'\\]|'(?:\\.|[^'\\])*')*)\)")
def rows(table):
 for line in s.splitlines():
  if line.startswith('INSERT INTO `'+table+'` VALUES '):
   for m in rx.finditer(line):
    yield next(csv.reader([m[1]],quotechar="'",escapechar='\\'))
def norm(v):return ''.join(c for c in unicodedata.normalize('NFD',v.lower()) if unicodedata.category(c)!='Mn').replace('v','u').strip('1 234')
nodes={v[0]:v for v in rows('lemmario')};rules={v[2]:v for v in rows('wfr')}
wanted='actum actus agere ago cognosco cognosco corpus cursus facere facio factus factum ferrum fluere fluo fluxus finis finire finio fundo fundus iactus iacio iaceo labor laboro mensura metior nutrio nutritio ordo ordino sensus sentio similis sonitus sono sonus tempus vestitus vestio vox volo acer sol'.split();selected={norm(x) for x in wanted};hits=[]
for ri in rows('wfr_rel'):
 i,g,o,k,tag=ri[:5];I=nodes.get(i);O=nodes.get(o);R=rules.get(k)
 if I and O and R and norm(O[1]) in selected:hits.append(dict(i=i,iw=I[1],ip=I[7],o=o,ow=O[1],op=O[7],k=k,category=R[0],type=R[1],prefix=R[3],suffix=R[6],status=tag))
print('WFL',len(nodes),len(rules),len(hits));print('WFL_TARGET',[(r['iw'],r['ow'],r['category'],r['type'],r['suffix'],r['k']) for r in hits][:90])
br=(A/'LiLa.ttl').read_text();edl=collections.defaultdict(set)
for w,i in re.findall(r'Etymology for: ([^"()]+?) \((la\d+)\)',br):
 if norm(w) in selected:edl[norm(w)].add(i)
print('EDL', {k:sorted(v) for k,v in edl.items()});jout['WFL']=hits;jout['EDL']={k:sorted(v) for k,v in edl.items()}
(A/'scope-join-private.json').write_text(json.dumps(jout));(A/'scope-aggregate.json').write_text(json.dumps(co))
