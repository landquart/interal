"""Additional contextual diagnostic for the pinned development encoder.
No sentence is treated as sense-aligned. Source bytes and token locators preserved.
"""
import collections,hashlib,json,pathlib,unicodedata,urllib.request
HERE=pathlib.Path(__file__).resolve().parent
def run(rows,predictions,A,B,encode,sim,metrics,cache):
 lock=json.loads((HERE/'pud-lock.json').read_text());cache.mkdir(parents=True,exist_ok=True)
 needed={(r['language'],unicodedata.normalize('NFC',r['lemma'])) for r in rows}
 hits=collections.defaultdict(list); receipts=[]
 for src in lock['sources']:
  lang=src['language'];path=cache/src['path']
  if not path.exists():
   url='https://raw.githubusercontent.com/'+src['repository']+'/'+src['revision']+'/'+src['path']
   with urllib.request.urlopen(url,timeout=90) as r:data=r.read()
   assert len(data)==src['bytes'] and hashlib.sha256(data).hexdigest()==src['sha256']
   tmp=path.with_suffix('.partial');tmp.write_bytes(data);tmp.replace(path)
  raw=path.read_bytes();assert len(raw)==src['bytes'] and hashlib.sha256(raw).hexdigest()==src['sha256']
  sentence=None;sent_id=None;pending=[];sentences=0
  def flush():
   if sentence is not None:
    for key,loc in pending:hits[key].append({**loc,'sentId':sent_id,'sentence':sentence})
  for line,b in enumerate(raw.splitlines(),1):
   t=b.decode('utf-8')
   if not t:
    flush();sentence=None;sent_id=None;pending=[]
   elif t.startswith('# sent_id = '):sent_id=t[len('# sent_id = '):];sentences+=1
   elif t.startswith('# text = '):sentence=t[len('# text = '):]
   elif not t.startswith('#'):
    fields=t.split('\t')
    if len(fields)!=10 or not fields[0].isdigit():continue
    key=(lang,unicodedata.normalize('NFC',fields[2]))
    if key in needed:pending.append((key,{'source':src['repository'],'revision':src['revision'],'line':line,'tokenId':fields[0],'surface':fields[1],'upos':fields[3],'tokenSHA256':hashlib.sha256(b).hexdigest()}))
  flush();receipts.append({**src,'sentences':sentences})
 cohort=[];uncovered=[]
 for i,(r,p) in enumerate(zip(rows,predictions,strict=True)):
  matches=hits.get((r['language'],unicodedata.normalize('NFC',r['lemma'])),[])
  if not matches:uncovered.append(r['id']);continue
  # The same spelling may contain several senses; no reference label is used for occurrence selection.
  vectors=encode([x['surface']+': '+x['sentence'] for x in matches])
  direct=[sim(A[i],v) for v in vectors]
  gloss_match=[sim(B[i],v) for v in vectors]
  j=max(range(len(matches)),key=lambda j:(gloss_match[j],-j))
  mean=sum(direct)/len(direct)
  cohort.append({'id':r['id'],'language':r['language'],'familyId':r['familyId'],'reference':r['reference'],
   'gloss_cosine':p['gloss_cosine'],'corpus_mean':mean,'corpus_max':max(direct),'gloss_selected_context':direct[j],
   'gloss_corpus_mean':(p['gloss_cosine']+mean)/2,'occurrences':[{k:v for k,v in x.items() if k!='sentence'}|{'sentenceSHA256':hashlib.sha256(x['sentence'].encode()).hexdigest(),'targetCosine':direct[k],'glossCosine':gloss_match[k]} for k,x in enumerate(matches)]})
 methods=['gloss_cosine','corpus_mean','corpus_max','gloss_selected_context','gloss_corpus_mean']
 return {'schema':'stage53-pud-context/1','sourceReceipts':receipts,'totalRows':len(rows),'coveredRows':len(cohort),'uncovered':uncovered,
  'coveredByLanguage':dict(collections.Counter(r['language'] for r in cohort)),
  'metrics':{k:metrics(cohort,k) for k in methods},'byLanguage':{l:{k:metrics([r for r in cohort if r['language']==l],k) for k in methods} for l in ['en','de','fr','es','it','ru']},
  'occurrenceCount':sum(len(r['occurrences']) for r in cohort),'rows':cohort,
  'senseAlignment':'unknown; contextual attestation at exact spelling/lemma only','establishesMembership':False,'affectsA':False,'independentTestUsed':False}
