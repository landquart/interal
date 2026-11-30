#!/usr/bin/env python3
"""Locked GLeMM retrieval audit. Source records are candidates, never permissions."""
import argparse, bz2, hashlib, io, json, unicodedata as ud, zipfile
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor

REV='395020177a96a81177582fb59664509ff015f934'
ARCHIVE='192fc1cb8b9521f68c57b6b80d4afad50e94fe0847c3da11bab2a7fc1c3ecd40'
QUERIES='ee6b307b2b9142cb79654d788654f3eb06def2605260d862977464df11a6294e'
VERSION='isolated-morphology-import/1.0.2'
LANG={'deu':'de','eng':'en','esp':'es','fra':'fr','ita':'it','rus':'ru'}
COUNTS={'deu':[42438,136248],'eng':[271496,779170],'esp':[19548,70531],'fra':[86526,271343],'ita':[9569,121400],'rus':[261713,732633]}
PUNCT=str.maketrans({'’':"'",'‘':"'",'ʼ':"'",'‐':'-','‑':'-','‒':'-','–':'-'})
def stable(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def digest(x):return hashlib.sha256(stable(x).encode()).hexdigest()
def keys(lang,word):
 c=ud.normalize('NFC',word);e=c.lower();p=e.translate(PUNCT)
 l=ud.normalize('NFC',''.join(x for x in ud.normalize('NFD',p) if not ud.category(x).startswith('M')))
 return set([c,e,p,l]+([p.replace('ß','ss')] if lang=='de' else [])+([p.replace('ё','е')] if lang=='ru' else []))
def fields(data):return data.decode('utf-8','strict').rstrip('\n').removesuffix('\r').split('\t')
def scan(task):
 archive,a,l3,kind,expected,queries=task
 lang=LANG[l3];artifact=a['id'];sha=a['sha256'];index={}
 for id_,_,word in queries:
  for k in keys(lang,word):index.setdefault(k,set()).add(id_)
 hits={q[0]:[] for q in queries};selected=[];count=0
 with zipfile.ZipFile(archive) as z:
  raw=z.read(a['path'])
  if len(raw)!=a['bytes'] or hashlib.sha256(raw).hexdigest()!=sha:raise ValueError('source pin mismatch '+artifact)
  with bz2.BZ2File(io.BytesIO(raw)) as stream:
   header=fields(stream.readline());required=['lemma1','cat1','lemma2','cat2','stem','exponent1','exponent2']+(['definition2','lemmatized_definition2'] if kind=='defs' else [])
   if len(header)!=len(set(header)) or not set(required)<=set(header):raise ValueError('invalid header '+artifact)
   i1,i2=header.index('lemma1'),header.index('lemma2')
   for physical,data in enumerate(stream,2):
    fs=fields(data);count+=1
    if len(fs)!=len(header) or not fs[i1].strip() or not fs[i2].strip():raise ValueError(f'invalid row {artifact}:{physical}')
    matches=set()
    for i in [i1,i2]:
     for k in keys(lang,fs[i]):matches.update(index.get(k,()))
    if matches:
     rh=hashlib.sha256(data).hexdigest();eid='evidence:'+digest([artifact,REV,sha,None,physical,rh,VERSION]);loc=[artifact,physical,rh,eid]
     selected.append(loc)
     for q in matches:hits[q].append(loc)
 if count!=expected:raise ValueError('published count mismatch '+artifact)
 return {'artifact':artifact,'language':lang,'sha256':sha,'bytes':a['bytes'],'records':count,'selected':len(selected)},selected,hits

def audit(archive,query_path):
 archive=Path(archive)
 with archive.open('rb') as f:archive_sha=hashlib.file_digest(f,'sha256').hexdigest()
 if archive_sha!=ARCHIVE:raise ValueError('unexpected archive SHA-256')
 qb=Path(query_path).read_bytes()
 if hashlib.sha256(qb).hexdigest()!=QUERIES:raise ValueError('unexpected query manifest SHA-256')
 queries=json.loads(qb);assert len(queries)==106 and len({q[0] for q in queries})==106
 tasks=[]
 with zipfile.ZipFile(archive) as z:
  names=z.namelist();assert len(names)==len(set(names))
  manifest=json.loads(z.read('source-lock.json'));items={x['path']:x for x in manifest['artifacts']};assert len(items)==12
  for l3,counts in COUNTS.items():
   for kind,n in zip(['defs','pairs'],counts):
    a=items[f'GLeMM/{l3}/{kind}.tsv.bz2']
    assert [a[k] for k in ['id','source','resource','revision','language','format','license']]==[f'GLeMM:{l3}:{kind}.tsv.bz2','GLeMM','2.0',REV,l3,'glemm_'+kind,'CC-BY-4.0']
    tasks.append((str(archive),a,l3,kind,n,[q for q in queries if q[1]==LANG[l3]]))
 with ProcessPoolExecutor(max_workers=4) as pool:results=list(pool.map(scan,tasks))
 all_hits={q[0]:[] for q in queries};selected=[];artifacts=[]
 for artifact,locators,hits in results:
  artifacts.append(artifact);selected.extend(locators)
  for id_,locs in hits.items():all_hits[id_].extend(locs)
 assert sum(a['records'] for a in artifacts)==2802615 and len({x[3] for x in selected})==len(selected)
 cases=[{'id':i,'language':l,'lemma':w,'candidateRecords':len(all_hits[i]),'locatorDigest':digest(all_hits[i]),'establishesCorrespondence':False,'establishesMembership':False} for i,l,w in queries]
 summary={'schema':'interal-stage44-glemm-archive-audit/1','sourceRevision':REV,'archiveSHA256':archive_sha,'querySHA256':QUERIES,'verifiedFiles':len(artifacts),'physicalRows':sum(a['records'] for a in artifacts),'selectedRecords':len(selected),'sourceObservations':2*len(selected),'cases':len(cases),'casesWithCandidates':sum(c['candidateRecords']>0 for c in cases),'previousCasesWithCandidates':sum(c['candidateRecords']>0 for c in cases if c['id'].startswith('et32:')),'newCasesWithCandidates':sum(c['candidateRecords']>0 for c in cases if c['id'].startswith('fresh:')),'automaticallyPromoted':0,'locatorDigest':digest(selected),'artifacts':artifacts,'caseSummaries':cases,'productionChanged':False,'independentTestUsed':False}
 return summary,all_hits

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive');p.add_argument('queries');p.add_argument('output');p.add_argument('--locators');a=p.parse_args()
 summary,locators=audit(a.archive,a.queries)
 with open(a.output,'x',encoding='utf-8') as f:f.write(stable(summary)+'\n')
 if a.locators:
  with open(a.locators,'x',encoding='utf-8') as f:f.write(stable(locators)+'\n')
 print(stable({k:v for k,v in summary.items() if k not in ('artifacts','caseSummaries')}))
