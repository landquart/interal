import urllib.request as U, json, hashlib, pathlib
P=pathlib.Path('/tmp');meta={}
for entry in json.loads(pathlib.Path(__file__).with_name('r28-freeling-lock.json').read_text()):
 url=entry['url'];l=url.split('/data/')[1].split('/')[0];name=url.rsplit('/',1)[1]
 p=P/(('r28-'+l+'-tagset.dat') if name=='tagset.dat' else ('r28-free-'+l+'-'+name))
 if not p.exists():
  with U.urlopen(url,timeout=45) as r:data=r.read(entry['size']+1)
  if len(data)!=entry['size'] or hashlib.sha256(data).hexdigest()!=entry['sha256']:raise ValueError('unregistered input: '+url)
  p.write_bytes(data)
 assert p.stat().st_size==entry['size'] and hashlib.file_digest(p.open('rb'),'sha256').hexdigest()==entry['sha256']
 if name!='tagset.dat':meta[str(p)]=[entry['revision'],url,entry['size'],entry['sha256']]
(P/'r28-freeling-inputs.json').write_text(json.dumps(meta))
