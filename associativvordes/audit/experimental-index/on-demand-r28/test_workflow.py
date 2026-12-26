"""Entry-point integration checks: python test_workflow.py --r28 ... --d423 ... --v5 ... [--kaikki ... --ruwordnet ... --glemm ... --morphynet ...]"""
import argparse,sys,json,tempfile,subprocess,time,sqlite3,hashlib,statistics
from pathlib import Path
from engine import METHOD,Engine
def run(args):
 with tempfile.TemporaryDirectory() as tmp:
  tmp=Path(tmp);cli=Path(__file__).with_name('verify_candidate.py')
  base=[sys.executable,str(cli),'--r28',args.r28,'--d423',args.d423,'--v5',args.v5,'--cache',str(tmp/'cache.sqlite')]
  def req(rows,flags=(),err=False):
   p=subprocess.run(base+list(flags)+['--lines'],input=''.join(json.dumps(z,ensure_ascii=False)+'\n' for z in rows),text=True,capture_output=True,check=True)
   o=[json.loads(s) for s in p.stdout.splitlines()];assert len(o)==len(rows),(o,p.stderr)
   assert all(v['ok']!=err for v in o),o
   return o
  def row(k,l,**v):return dict(kind=k,lang=l,**v)
  # Both accidental dedicated sidecar pointing at an unrelated DB and opening a D423/r28 path must be rejected before writes.
  from engine import sidecar
  unrelated=tmp/'unrelated.sqlite';b=sqlite3.connect(unrelated);b.execute('create table untouched(x)');b.commit();b.close();before=hashlib.sha256(unrelated.read_bytes()).hexdigest()
  for path,protect in [(unrelated,set()),(Path(args.r28),{Path(args.r28).resolve()})]:
   try:sidecar(path,0x44564331,protect,args.v5)
   except ValueError:pass
   else:raise AssertionError('sidecar overwrote non-owned input')
  assert hashlib.sha256(unrelated.read_bytes()).hexdigest()==before
  raw=row('search','en',element='king',word='disking');rw=row('component','en',family='surface:en:king',target='10231515-n',word='disking',address={'shard':'members/en/12.json.gz','ordinal':237},component=0,evidence=0)
  port=row('source_witness','en',family='ety:bf9fd8af6f40',target='carry',word='port',source_record='WOLD:English-10-91-1',address={'shard':'members/en/cf.json.gz','ordinal':5102})
  donor=row('donor','it',family='ety:f41b9a542434',target='same_immediate_donor',word='volare',other_word='volere',donor_ordinals=[0,1])
  dref=row('derivative','ru',family='et11:family:alter',target='другой',word='альтернативный',pos='A',sense='et11:sense:1771')
  merch=row('derivative','en',family='merc',target='торговля',word='merchandiser',pos='N',sense='merchandiser%1:18:00::',address={'shard':'members/en/91.json.gz','ordinal':7939})
  prim=row('primary','it',family='tex',target='ткать',word='tessere',pos='V',sense='primary:1069',target_scope='01518924-v')
  badpri=row('primary','fr',family='hered',target='наследовать',word='hériter',pos='V',sense='primary:363',target_scope='02315525-v')
  requests=[raw,rw,dict(rw,target='not_that_reading'),raw,port,donor,dict(donor,other_word='another'),dref,merch,dict(merch,pos='V'),dict(merch,target='другое'),dict(merch,address={'shard':'members/en/91.json.gz','ordinal':7937}),prim,dict(prim,target_scope='different'),badpri,row('inventory','de'),row('targets','ru',element='alter'),row('discover','ru',family='alter',target='другой',word='альтернативный'),row('screen','ru',family='alter',target='другой',v5_family='family:alter',word='безальтернативный')]
  result=req(requests);vals=[x['result'] for x in result]
  assert vals[0]==vals[3] and vals[0]['rows'][0]['status']=='search_candidate' and vals[0]['rows'][0]['address']==rw['address']
  assert [v['status'] for v in vals[1:3]]==['incompatible','insufficient_evidence']
  assert vals[4]['status']=='insufficient_evidence' and vals[4]['guards'];assert vals[5]['status']=='incompatible' and vals[6]['status']=='insufficient_evidence'
  assert vals[7]['status']==vals[8]['status']=='confirmed' and vals[8]['addresses'][0]['ordinal']==7939
  assert all(v['status']=='insufficient_evidence' for v in vals[9:12]);assert vals[12]['status']=='confirmed' and vals[13]['status']=='insufficient_evidence' and vals[14]['status']=='incompatible'
  assert vals[15]['registered_members']==10078319 and vals[15]['verified_D423']==8188;assert vals[16][0]['id']=='et11:family:alter'
  assert any(v['sense']=='et11:sense:1771' for v in vals[17]) and vals[18]['rows'][0]['status']=='search_candidate'
  bad=dict(raw,limit=0);req([bad],err=True)
  # Pagination must include every member once in source order, independent of any semantic query.
  z=row('search','ru',v5_family='family:alter',limit=40);p=req([z])[0]['result']
  pages=req([dict(z,offset=i) for i in range(0,p['total'],40)]);alladdr=[(r['address']['shard'],r['address']['ordinal']) for pg in pages for r in pg['result']['rows']];assert len(set(alladdr))==len(alladdr)==p['total']
  # A frequency revision replaces only the frequency dependents. Same key must still hit semantic cache.
  def package(ipm,sup):
   f=tmp/'rank.json';f.write_text(json.dumps({'1':{'tessere':ipm}}));j=tmp/'sources.json';j.write_text(json.dumps({'format':'local-scope-frequency/1','supersedes':sup,'sources':[{'type':'rank_ipm','file':f.name,'id':'test-only','language':'it','category':'mixed','complete':False,'sha256':hashlib.sha256(f.read_bytes()).hexdigest()}]}));return ['--frequency-manifest',str(j)]
  f0=row('frequency','de',word='regulär');profile=req([f0])[0]['result'];assert abs(profile['F_exact']-40.70441288267986)<1e-9
  ftop=row('frequency','it',word='tessere');fp1=req([ftop],package(2,[]))[0]['result'];fp2=req([ftop],package(80,[]))[0]['result'];assert fp2['F_lower']>fp1['F_lower'] and fp2['level']=='spelling_only_not_sense'
  v=req([prim,prim],package(2,[]));assert v[0]['result']['semantic_cache_hit'] and v[1]['result']['spelling_frequency_cache_hit']
  v=req([prim],package(80,['IMC']))[0]['result'];assert v['semantic_cache_hit'] and not v['frequency_cache_hit'] and v['spelling_frequency'][0]['ipm']=='80' and v['status']=='insufficient_evidence'
  assert req([prim])[0]['result']['status']=='confirmed'
  # An appended rank file never invalidates etymology. Only a same-population, scoped and dated
  # operator-reviewed count may pass the gate after withdrawing the old source. Test data only.
  den=tmp/'receipt.json';den.write_text(json.dumps({'N':1000000,'population':'fixture-2026','language':'it','denominator_unit':'word_tokens'}))
  occ=tmp/'occ.jsonl';occ.write_text(json.dumps({'word':'tessere','pos':'V','sense':'01518924-v','affirmed':True,'address':'fixture-token:1','population':'fixture-2026'})+'\n')
  item={'type':'reviewed_occurrences','file':occ.name,'id':'new-fixture','N':1000000,'population':'fixture-2026','language':'it','reviewer':'regression fixture only','sha256':hashlib.sha256(occ.read_bytes()).hexdigest(),'denominator_receipt':{'file':den.name,'sha256':hashlib.sha256(den.read_bytes()).hexdigest()}}
  j=tmp/'observed.json';j.write_text(json.dumps({'format':'local-scope-frequency/1','supersedes':['IMC'],'sources':[item]}))
  alt=req([prim],['--frequency-manifest',str(j)])[0]['result'];assert alt['semantic_cache_hit'] and alt['status']=='confirmed' and alt['local_scope_evidence'][0]['lower_ipm']=='1'
  # The same token repeated is not two observations.
  occ.write_text(occ.read_text()*2);item['sha256']=hashlib.sha256(occ.read_bytes()).hexdigest();j.write_text(json.dumps({'format':'local-scope-frequency/1','supersedes':['IMC'],'sources':[item]}));req([prim],['--frequency-manifest',str(j)],err=True)
  cat=req([row('catalog','fr',family='hered',target='наследовать',status='incompatible',word='hériter')])[0]['result'];assert cat['total']>=1 and all(x['frozen_status']=='incompatible' for x in cat['rows'])
  # Local review: synthetic provenance fixture (tests only), explicit human authority, non-overwrite, file-change fail closed.
  rawfile=tmp/'local-notes.txt';rawfile.write_bytes(b'demonstration only')
  h=hashlib.sha256(rawfile.read_bytes()).hexdigest();claim=row('local_derivative','ru',family='local:example',target='test concept only',word='безальтернативный',pos='A',sense='local:demo',address={'shard':'members/ru/0f.json.gz','ordinal':2827})
  receipt={'claim':claim,'reviewer':'fixture-not-a-scientific-review','methodology':METHOD,'sources':[{'id':'fixture','file':rawfile.name,'sha256':h,'offset':0,'length':len(rawfile.read_bytes()),'excerpt_sha256':h}],'criteria':{k:{'status':'unresolved','reason':'test fixture: not established','refs':['fixture']} for k in ['etymology','permitted_form','meaning_link']}}
  lf=['--reviews',str(tmp/'review.sqlite'),'--evidence-root',str(tmp)]
  assert req([claim],lf)[0]['result']['status']=='insufficient_evidence';assert req([receipt],lf+['--register-review'])[0]['result']['registered']
  v=req([claim],lf)[0]['result'];assert v['authority']=='local_human_review__not_D423' and v['status']=='insufficient_evidence'
  rawfile.write_bytes(b'changed');req([claim],lf,err=True)
  print('PASS: raw search, pagination, catalogue separation, D423 and r28, scoped guards, primary criteria, cache revision, local review provenance; registered 10,078,319 memberships / 8,188 protected records')
  if args.kaikki and args.ruwordnet:
   fresh=row('probe','ru',family='et11:family:alter',target='другой',word='безальтернативный',pos='A',sense='RuWordNet:137211-A-200333',address={'shard':'members/ru/0f.json.gz','ordinal':2827},parent_id='et11:membership:1771',parent_sense='et11:sense:1771',parent_source_reading='106848-A-202281',parent_ordinal=2808)
   assert not req([dict(fresh,kind='discover')])[0]['result'],'case already present in r28'
   opts=['--kaikki',args.kaikki,'--ruwordnet',args.ruwordnet];t=time.perf_counter();v=req([fresh]+[fresh]*8+[dict(fresh,sense='RuWordNet:0000-A-111'),dict(fresh,parent_sense='wrong'),dict(fresh,parent_ordinal=2827)],opts)
   assert v[0]['result']['status']=='confirmed' and not v[0]['result']['semantic_cache_hit'] and all(a['result']['semantic_cache_hit'] for a in v[1:9]) and all(x['result']['status']=='insufficient_evidence' for x in v[9:])
   damaged=tmp/'damaged.xml';damaged.write_text('<senses/>')
   req([fresh],['--kaikki',args.kaikki,'--ruwordnet',str(damaged)],err=True)
   print('Fresh optional RU cold / warm median milliseconds',v[0]['query_ms'],statistics.median(x['query_ms'] for x in v[1:9]))
  if args.kaikki and args.glemm and args.morphynet:
   e=row('probe','en',family='et11:family:memor',target='помнить',word='rememorize',pos='V',sense='GLeMM2:en:145076',address={'shard':'members/en/f1.json.gz','ordinal':3046},parent_ordinal=2995,parent_id='et11:membership:6943',parent_sense='et11:sense:6943')
   opts=['--kaikki',args.kaikki,'--morphynet',args.morphynet,'--glemm',args.glemm];v=req([e,e,dict(e,sense='GLeMM2:en:145077')],opts);assert v[0]['result']['status']=='confirmed' and v[1]['result']['semantic_cache_hit'] and v[2]['result']['status']=='insufficient_evidence',v
   neg=row('definition_witness','fr',family='ag',target='действовать',word='actionnaire',pos='N',sense='GLeMM2:fr:1037',parent_sense='et11:sense:1583',address={'shard':'members/fr/02.json.gz','ordinal':694},parent_ordinal=687)
   nn=req([neg,dict(neg,word='action')],opts);assert nn[0]['result']['status']=='incompatible' and nn[1]['result']['status']=='insufficient_evidence'
   print('Independent GLeMM replay cold / warm milliseconds',v[0]['query_ms'],v[1]['query_ms'])
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('r28','d423','v5','kaikki','ruwordnet','glemm','morphynet'):p.add_argument('--'+k,required=k in ('r28','d423','v5'))
 run(p.parse_args())
