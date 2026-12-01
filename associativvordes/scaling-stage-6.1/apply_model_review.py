#!/usr/bin/env python3
"""Apply exact owner decisions to archival readings, preserving every membership.
Model IDs in this overlay are archival, not canonical production identities.
"""
import argparse, base64, csv, hashlib, io, json, lzma, sqlite3, zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
PIN='5ee25321c63f078effe948b4fb991586ef7c46b41d27240d1869d4d6bdef835b'
SON={'10897','10909','10921','10947','10957'}
STRESS={'11234','11241','11250','11258','11265','11270','11271'}
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def require(b,msg):
 if not b:raise ValueError(msg)
def read_registry(doc):
 require(sha(doc.read_bytes())==PIN,'registry pin')
 with zipfile.ZipFile(doc) as z:root=ET.fromstring(z.read('customXml/interal_review10.xml'))
 def table(name):
  x=next(x for x in root if x.get('name')==name);b=lzma.decompress(base64.b64decode(x.text));require(sha(b)==x.get('sha256'),'payload pin '+name);return list(csv.DictReader(io.StringIO(b.decode('utf-8-sig')),delimiter='\t'))
 return table('registry_review13.tsv'),table('ipm_per_source.tsv')
def scope(r):return tuple(r[k] for k in ('registerId','family','language','lemma','sense'))
def compile_overlay(reg,decisions):
 byid={r['id']:r for r in reg};require(len(byid)==len(reg)==12890,'registry identity')
 require({d['id'] for d in decisions}=={'M61-01','M61-02'},'decision scope')
 result=[]
 for d in decisions:
  is_son=d['id']=='M61-01';require(d['ownerDecision']==('accept_proposed_distinct_model' if is_son else 'reject_proposal_to_retain_both_model_alternatives'),'owner decision')
  require({r['registerId'] for r in d['records']}==(SON if is_son else STRESS),'exact ID set')
  for r in d['records']:
   x=byid[r['registerId']];require((x['family'],x['language'],x['word'],x['sense'],x['current_status'])==('son' if is_son else 'strict',r['language'],r['lemma'],r['sense'],'confirmed'),'archival scope mismatch')
   family=d['family'];require(family==('son' if is_son else 'strig'),'current family scope')
   model='archive-model:'+sha(canon(['son',r['language'],'analogical:sound:radar'])) if is_son else None
   result.append({**r,'family':family,'archivedFamily':x['family'],'membershipBefore':x['current_status'],'membershipAfter':x['current_status'],'ownerTask':d['id'],'archivedModel':x['archived_model'],'previousModelStatus':x['target_model_status'],'modelId':model,'modelStatus':'owner_accepted_analogical_formation' if is_son else 'unresolved_single_primary_formation','modelAlternativesAccepted':[],'history':x['formal_chain'],'semanticHistory':x['semantic_chain'],'sources':x['sources'],'canonicalModelId':None,'representative':None,'A':None,'P':None,'calculationStatus':'pending_complete_model_and_frequency' if is_son else 'unresolved_model_not_selected'})
 require(len(result)==len({scope(r) for r in result})==12,'overlay uniqueness')
 return sorted(result,key=lambda r:int(r['registerId']))
def lookup(rows,key):
 matches=[r for r in rows if scope(r)==tuple(key)];require(len(matches)<=1,'ambiguous scope');return matches[0] if matches else None
def verify(rows):
 controls=0
 for r in rows:
  k=scope(r);require(lookup(rows,k)==r,'exact lookup');require(r['membershipBefore']==r['membershipAfter']=='confirmed','membership change')
  for i in range(len(k)):
   bad=list(k);bad[i]+=':other';require(lookup(rows,bad) is None,'scope spillover');controls+=1
  for other in rows:
   if other is r:continue
   require(lookup(rows,(other['registerId'],*k[1:])) is None,'wrong archival ID');controls+=1
 require(len({r['modelId'] for r in rows if r['modelId']})==5,'sonar model count')
 require(all(r['modelId'] is None and not r['modelAlternativesAccepted'] for r in rows if r['registerId'] in STRESS),'stress fabricated model')
 require(lookup(rows,('10897','son','es','sonar','издавать звук')) is None,'Spanish verb contamination')
 return {'exactRows':len(rows),'acceptedModelRows':5,'unresolvedModelRows':7,'changedMemberships':0,'scopeNegativeControls':controls+1}
def main(doc,ledger,out):
 reg,freq=read_registry(doc);d=json.loads(ledger.read_text());rows=compile_overlay(reg,d['decisions']);tests=verify(rows)
 # Preserve old IPM observations explicitly as archival, not current 23-source frequency.
 historical=[r for r in freq if r['id'] in SON|STRESS]
 receipt={'schema':'stage61-model-owner-overlay/1','registrySHA256':PIN,'ledgerSHA256':sha(ledger.read_bytes()),'rows':rows,'archivedIPMObservations':historical,'archivedIPMScope':'historical list version; not disambiguated sense IPM or refreshed full 23-source profile','tests':tests,'scientificAcceptance':False,'productionChanged':False}
 out.write_bytes(canon(receipt)+b'\n');print(json.dumps({'sha256':sha(out.read_bytes()),'archivedObservations':len(historical),**tests}))
if __name__=='__main__':
 p=argparse.ArgumentParser();[p.add_argument(x,type=Path) for x in ('registry','ledger','out')];a=p.parse_args();main(a.registry,a.ledger,a.out)
