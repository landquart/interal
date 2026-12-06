import json,gzip,zipfile,base64,collections,hashlib,sqlite3,re,sys
from pathlib import Path
D,W,O=map(Path,sys.argv[1:]);sys.path.insert(0,str(W));from stage643_historical_replay_locks import EDITIONS
q=list(map(json.loads,gzip.open(O/'result313/remaining-model-scopes.jsonl.gz','rt')));targets={(r['language'],r['word']) for r in q};c=sqlite3.connect(O/'result313/index.sqlite');parents=set(c.execute('select language,word from lexical_identity'));keys=targets|parents
out=[]
for l,(pin,hash0) in EDITIONS.items():
 z=zipfile.ZipFile(D / ('gh-'+str({'de': 15888987561, 'en': 15888429424, 'es': 15887999011, 'fr': 15890127675, 'it': 15889828879, 'ru': 15889247612}[l])+'.zip'));rec=json.loads(z.read('receipt.json'));assert rec['original_pin_match'] and rec['source_sha256']==pin;h=hashlib.sha256();n=0
 for line in gzip.GzipFile(fileobj=z.open('records.jsonl.gz')):
  h.update(line);n+=1;r=json.loads(line);assert r['source_sha256']==pin
  raw=base64.b64decode(r['raw_base64'],validate=True);assert hashlib.sha256(raw).hexdigest()==r['raw_sha256'];
  if (r['language'],r['word']) not in keys:continue
  a=json.loads(raw);assert (a['lang_code'],a['word'])==(r['language'],r['word']);
  out.append({**{k:r[k] for k in ('edition','source_sha256','line','raw_sha256','language','word')},'pos':a.get('pos'),'text':a.get('etymology_texts',[]) or ([a['etymology_text']] if a.get('etymology_text') else []),'links':a.get('etymology_links',[]),'templates':[{k:t[k] for k in ('name','args') if k in t} for t in a.get('etymology_templates',[])],'slots':[{'slot':i,'glosses':s.get('glosses',[]),'form_of':bool(s.get('form_of') or s.get('alt_of'))} for i,s in enumerate(a.get('senses',[]))]})
 assert h.hexdigest()==hash0 and n==rec['counts']['records'];print(l,n,flush=True)
(O/'article-cache.jsonl.gz').write_bytes(gzip.compress(''.join(json.dumps(x,ensure_ascii=False,sort_keys=True)+'\n' for x in out).encode(),mtime=0));print(len(out),flush=True)
for l in ['es','fr','it']:
 print('\n',l);v=[r for r in out if r['edition']==l and r['language']==l and (l,r['word']) in targets and r['text']];print(len(v));print('\n'.join(str((r['word'],r['text'][:1]))[:300] for r in v[:70]))
