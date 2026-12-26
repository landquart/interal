from pathlib import Path
import json,collections,gzip,re,hashlib,zipfile,xml.etree.ElementTree as E,sys
A=Path('/workspace/library-files/primary_restore');K=Path('/workspace/scratch/61b362d85208/interal641/kaikki/en.gz');zz=A/'auxiliary/semcor.zip'
rows=sum([json.load(open('/tmp/r27-'+s+'.json')) for s in ['pilot','remainder']],[]);targets=collections.defaultdict(set);native={};separate=set()
tags={'N|PL':('noun',{'plural'}),'V|PST':('verb',{'past'}),'V|V.PTCP;PST':('verb',{'past','participle'}),'V|V.PTCP;PRS':('verb',{'present','participle'}),'V|PRS;3;SG':('verb',{'present','singular','third-person'})}
for path,j,fid,lid,ci,ei,st,en,p,w,sf,suf,rr,old in rows:
 for base,ending,tag,line in rr:targets[p].add((w,tag))
words={w for ts in targets.values() for w,t in ts};wbytes={w.encode() for w in targets}|{w.encode() for w in words};rx=re.compile(rb'"word"\s*:\s*"([^"\\]*)"')
assert hashlib.file_digest(K.open('rb'),'sha256').hexdigest()=='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99'
for ln,b in enumerate(gzip.open(K,'rb'),1):
 if not any(w in wbytes for w in rx.findall(b)):continue
 x=json.loads(b);p=x['word'];po=x.get('pos')
 if x.get('lang_code')!='en':continue
 if p in words and any(s.get('glosses') and not s.get('form_of') and not s.get('alt_of') and not set(s.get('tags',[]))&{'form-of','alternative','obsolete','archaic','no-gloss'} for s in x.get('senses',[])):separate.add(p)
 if p not in targets or po not in ('verb','noun'):continue
 forms=collections.defaultdict(list)
 for f in x.get('forms',[]):forms[f.get('form')].append(set(f.get('tags',[])))
 for w,t in targets[p]:
  pos,tt=tags[t]
  if pos!=po:continue
  for ft in forms[w]:
   if tt==ft:native.setdefault((p,w,t),ln);break
sc=collections.Counter()
with zipfile.ZipFile(zz) as z:
 for n in z.namelist():
  if '/tagfiles/' not in n or not n.endswith('.xml'):continue
  for v in E.fromstring(z.read(n)).iter('wf'):
   if v.get('cmd')!='done' or not v.text:continue
   p=v.get('lemma');w=v.text;pos=v.get('pos','')
   if not p or p not in targets or w not in words:continue
   # Original SemCor often stores broad NN/VB instead of Penn-number/tense. POS and exact lemma/form only; never infer tense from this tag.
   if pos.startswith('NN') and not pos.startswith('NNP'):pos='noun'
   elif pos.startswith('VB'):pos='verb'
   else:continue
   sc[p,w,pos]+=1
out=[];C=collections.Counter()
for path,j,fid,lid,ci,ei,st,en,p,w,sf,suf,rr,old in rows:
 by=[(t,ln,native[p,w,t]) for _,_,t,ln in rr if (p,w,t) in native]
 sem=any(sc[p,w,tags[t][0]] for t,ln,kl in by)
 if not by:C['no_same_native_paradigm']+=1;continue
 k=('old' if old else 'new');C[k]+=1;C[k+'_other_head']+=w in separate;C[k+'_SemCor']+=sem
 out.append([path,j,fid,lid,ci,ei,st,en,p,w,sf,suf,old,w in separate,sem,by])
print(C,'witnesses',len(out),'distinct addr',len({(a[0],a[1]) for a in out}),'semcor sha256',hashlib.file_digest(zz.open('rb'),'sha256').hexdigest(),flush=True)
Path('/tmp/r27-confirmed-private.json').write_text(json.dumps(out));Path('/tmp/r27-corroboration-stats.json').write_text(json.dumps(C))
