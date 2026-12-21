import os,json,io,time,hashlib,unicodedata as U,re,bisect
from pathlib import Path
import zstandard as z
P=Path(os.environ.get('FR_ANNOT_OUT','fr-annotation'))
source=os.environ['FR_C03_CORPUS']
def is_letter(c):return U.category(c).startswith('L')
def l_or_m(c):return U.category(c)[0] in ('L','M')
def words(t):
 raw=U.normalize('NFC',t);i=0;n=0
 while i<len(raw):
  if not l_or_m(raw[i]):i+=1;continue
  letter=False
  while i<len(raw):
   if l_or_m(raw[i]):letter|=is_letter(raw[i]);i+=1;continue
   if raw[i] in "’'‐‑-" and i+1<len(raw) and l_or_m(raw[i+1]):i+=1;continue
   break
  n+=int(letter)
 return n
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
plans=[json.loads(l) for l in (P/'block-plan-C03.jsonl').open()]
with open(source,'rb') as f,z.ZstdDecompressor().stream_reader(f) as s,open(P/'span-audit-manifest.partial','w',buffering=1) as out:
 inp=io.TextIOWrapper(s)
 for plan in plans:
  b=plan['block']; m=P/f'blk-{b:05}.metrics.json';p=P/f'blk-{b:05}.jsonl.zst';side=P/f'blk-{b:05}.lexical-fallback.json'
  while not m.is_file() or not p.is_file():time.sleep(5)
  metric=json.loads(m.read_text())
  assert sha(p)==metric['sha256']
  an=P/f'blk-{b:05}.span-anomalies.json'; rawan={(d,a,e):s for d,a,e,s in json.loads(an.read_text())} if an.is_file() else {}
  seen=set(); entries=[];n=0;tota=0;gap=0; chunks_expected=0; chunks_nonempty=0
  def add(id,a,e,kind,raw,model=None):
   global tota,gap
   nn=words(raw);alph=sum(is_letter(c) for c in raw)
   if kind=='gap':
    if nn==0:return
    gap+=nn
   else:tota+=nn
   entries.append(dict(id=id,char_start=a,char_end=e,kind=kind,model_surface=model,eligible_raw_lexical_count=nn,covered_letters=alph,span_sha256=hashlib.sha256(raw.encode()).hexdigest()))
  with p.open('rb') as af,z.ZstdDecompressor().stream_reader(af) as ar:
   for l in io.TextIOWrapper(ar):
    d=json.loads(l);src=json.loads(next(inp)); assert d[:6]==[plan['start_row']+n,src['id'],src.get('source'),src.get('genre'),src.get('sha256'),src['words']]
    id=d[1];t=src['text']; assert hashlib.sha256(t.encode()).hexdigest()==d[4]; last=0;n+=1
    ranges=[(m.start(),m.start()+len(m.group().rstrip())) for m in re.finditer(r'\S[\s\S]{0,11799}(?=$|\s)|\S+',t) if any(c.isalpha() for c in m.group())]
    starts=[a for a,_ in ranges]; covered=set();chunks_expected+=len(ranges)
    for sent in d[6]:
     for a,e,ws in sent:
      assert 0<=last<=a<e<=len(t),(b,id,last,a,e,len(t))
      ix=bisect.bisect_right(starts,a)-1
      if ix>=0 and e<=ranges[ix][1] and any(c.isalpha() for c in t[a:e]):covered.add(ix)
      if a>last:add(id,last,a,'gap',t[last:a])
      k=(id,a,e)
      if k in rawan:
       add(id,a,e,'nontrivial_parent_normalization',t[a:e],rawan[k]);seen.add(k)
      last=e
    chunks_nonempty+=len(covered)
    assert len(covered)==len(ranges),(b,id,'independent missing lexical chunk',len(ranges),len(covered))
    assert last>0, (b,id,'independent empty document')
    if len(t)>last:add(id,last,len(t),'gap',t[last:])
  assert n==plan['records'] and seen==rawan.keys()
  tmp=side.with_suffix('.tmp'); tmp.write_text(json.dumps(entries,ensure_ascii=False)+'\n');tmp.replace(side)
  out.write(json.dumps(dict(block=b,file=side.name,sha256=sha(side),records=n,chunks_expected=chunks_expected,chunks_nonempty=chunks_nonempty,block_sha256=metric['sha256'],anomalies=len(rawan),unconfirmed_anomaly_raw_words=tota,unconfirmed_gap_raw_words=gap))+'\n')

assert n==plans[-1]["records"]
(P/"span-audit-manifest.partial").replace(P/"span-audit-manifest.jsonl")
