"""Exact parent source, complete 248-block count ledger, occurrence equality and documented stricter untouched strata. No new NLP."""
import zstandard as z,io,csv,gzip,zipfile,json,hashlib,re,unicodedata,heapq,collections,sqlite3
from pathlib import Path
A=Path('auxiliary');raw=next((A/'r19-imc-input/Interal').glob('*.jsonl.zst'));audit=zipfile.ZipFile(next((A/'r19-imc-input/Interal').glob('*.zip')));base=zipfile.ZipFile(next((A/'r19-imc-replay/Interal').glob('*.zip')));v2=zipfile.ZipFile(next((A/'r19-imc-v2/Interal').glob('*.zip')))
def stream(archive,name):
 b=archive.open(name);return io.BufferedReader(z.ZstdDecompressor().stream_reader(b)) if name.endswith('.zst') else b
bad=set()
for archive,name,old,pos in [(base,'it_mixed_50m.lemma.corrections.tsv.zst','model_lemma','upos'),(v2,'it_freq_audit2/output/it_mixed_50m.lemma.corrections_v2.tsv','v1_lemma','upos'),(audit,'it_freq_audit3/output/it_mixed_50m.lemma.corrections_v3.tsv','v2_lemma','v2_pos')]:
 for r in csv.DictReader(io.TextIOWrapper(stream(archive,name)),delimiter='\t'):bad.add((r['surface'],r[old],r[pos]))
for r in json.loads(audit.read('it_freq_audit3/output/it_mixed_50m.lemma.final_context_delta.json')):bad.add(tuple(r[:3]))
for r in json.loads(audit.read('it_freq_audit3/output/it_mixed_50m.lemma.context_corrections_v3.json')):bad.update(tuple(t) for t in r[1])
ex={json.loads(b)['id'] for b in stream(audit,'it_freq_audit3/foreign_mask_locators.jsonl.zst')}
m=json.loads(base.read('it_freq/input_manifest.json'));qa=json.loads(audit.read('it_freq_audit3/output/it_mixed_50m.lemma.audit_final.json'));N=qa['final_denominator'];assert m['input_sha256']==qa['v3_audit']['corpus_sha256']==hashlib.file_digest(raw.open('rb'),'sha256').hexdigest() and N==54019224 and m['documents']==62329 and len(m['blocks'])==248
d=sqlite3.connect('file:auxiliary/r18-final.sqlite?mode=ro',uri=True);freq='it/it_mixed_50m.lemma.cleaned_final_ipm6.json';assert d.execute('select sha256 from source where id=?',(freq,)).fetchone()[0]==hashlib.sha256(audit.read('it_freq_audit3/output/it_mixed_50m.lemma.cleaned_final_ipm6.json')).hexdigest()
Q={};skip={}
for i,w,p in d.execute("select id,lemma,pos from candidate join final_key_ledger using(id) where lang='it' and disposition='frequency_not_demonstrated'"):
 q=d.execute('select ipm from spelling where source_id=? and lemma=?',(freq,w)).fetchone();t=3 if p=='n' else .5
 if q and q[0]<t:skip[i]={'lemma':w,'role':'known_numerical_spelling_below_threshold','ipm':q[0]};continue
 Q[(w,{'n':'NOUN','v':'VERB'}[p])]=i
cue={324:r'mare|lago|fiume|pozzo|ocean|fondal|piscin|bottigli|bicchier|recipiente|pentol',1035:r'\bman[oi]\b|\bdita\b|\bpugno\b|impugn|bracci|\bpalmo\b',1052:r'corda|corde|muscol|tessut|filo|cavo|pelle|elastic|rete',1198:r'rotazion|\basse\b|ruot|perno|avvit|svita',793:r'risat|ridere|sonor|scoppi|udib|sorris|fragor|battut|contagios|soffoc|tratten|labbr|ilarit',932:r'\bil solo\b|\bdel solo\b|\bal solo\b|\bun solo\b',1143:r'\bil vero\b|\bdel vero\b|\bal vero\b|\bdal vero\b',1192:r'\bil volere\b|\bdel volere\b|\bal volere\b|\bun volere\b|\bsuo volere\b|\bmio volere\b',558:r'\bil morire\b|\bdel morire\b|\bnel morire\b',358:r'abitud|consuetudin|abitual|usanza|disposizion|mentale|mentali|costum'}
ident={i:k for k,i in Q.items()};cue={i:re.compile(v) for i,v in cue.items()};pop=collections.Counter();H=collections.defaultdict(list);blocks=collections.Counter();srows=collections.Counter();fs=io.BufferedReader(z.ZstdDecompressor().stream_reader(raw.open('rb')))
def normalize(s):return unicodedata.normalize('NFC',s.lower()).replace('’',"'").replace('ʼ',"'").replace('‐','-').replace('‑','-')
for block in m['blocks']:
 bid=block['id']; docs=[json.loads(fs.readline()) for _ in range(block['docs'])];v=json.load(stream(base,'it_freq/counts/'+bid+'.json.zst'))
 assert v['input_sha256']==block['sha256'] and v['source_words']==block['words']==sum(x['words'] for x in docs) and v['ids_sha256']==hashlib.sha256('\n'.join(o['id'] for o in docs).encode()).hexdigest()
 bare=collections.Counter();sf=collections.defaultdict(collections.Counter)
 for rows in v['counts'].values():
  for w,p,n in rows:
   if (w,p) in Q:bare[w,p]+=n
 for s,w,p,n in v['surface']:
  if (w,p) in Q:
   bare[w,p]-=n
   sf[s][Q[w,p]]+=n
 for (w,p),n in bare.items():
  assert n>=0
  if n:sf[w][Q[w,p]]+=n
 skip_surface={r[0] for r in v['multiword']};texts=[normalize(o['text']) for o in docs];combined='\0'.join(texts);good={}
 for s,cs in sf.items():
  if s in skip_surface or len(cs)!=1 or not s.isalpha() or not len(s)>1:continue
  i,n=next(iter(cs.items()))
  if (s,*ident[i]) in bad:continue
  # All substring occurrences (even inside longer words) are a superset. Equal count plus no multiword contribution localizes every token of this surface/lemma/POS without inventing token addresses.
  if combined.count(s)!=n or s.find(s,1)!=-1:continue
  # python str.count skips overlaps. Exclude self-overlapping strings entirely unless overlaps are explicitly ruled out.
  if any(s[:k]==s[-k:] and s+s[k:] in combined for k in range(1,len(s))):continue
  good[s]=i
 if not good:continue
 rx=re.compile('|'.join(map(re.escape,sorted(good,key=len,reverse=True))))
 for doc,txt in zip(docs,texts):
  if doc['id'] in ex or len(txt)!=len(doc['text']):continue
  for mx in rx.finditer(txt):
   surf=mx[0];i=good[surf];a,b=mx.span()
   if (a and (txt[a-1].isalnum() or txt[a-1]=='_')) or (b<len(txt) and (txt[b].isalnum() or txt[b]=='_')):continue
   sn=txt[max(0,a-75):b+75]
   if i in cue and not cue[i].search(sn):continue
   pop[i]+=1
   key=-int.from_bytes(hashlib.sha256(f'D424/r19/IMC/{i}/{bid}/{doc["id"]}/{a}'.encode()).digest());hs=H[i]
   if len(hs)<40 or key>hs[0][0]:
    row=(key,[bid,doc['id'],a,b,surf,sn])
    if len(hs)<40:heapq.heappush(hs,row)
    else:heapq.heapreplace(hs,row)
 for i in set(good.values()):blocks[i]+=1
assert not fs.readline()
out={i:{'word':w,'pos':p,'M':pop[i],'blocks_with_proven_surfaces':blocks[i],'sample':[v for _,v in sorted(H[i],reverse=True)]} for (w,p),i in Q.items()}
(A/'r19-imc-panel-local.json').write_text(json.dumps({'N':N,'keys':out,'skipped':skip,'masked_docs':len(ex)},ensure_ascii=False));print('SOURCE',N,'read',len(Q),'below',len(skip), 'M/n',[(i,x['M'],len(x['sample'])) for i,x in out.items()],flush=True)
