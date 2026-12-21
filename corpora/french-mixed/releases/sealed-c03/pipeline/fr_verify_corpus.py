#!/usr/bin/env python3
"""Check schema/counts/source IDs, normalization, visible identifiers and source/era flags on assembled records.
Does not release raw or attach a rights warranty. Samples are internal only."""
from pathlib import Path
import io,json,hashlib,unicodedata as U,sys,re,collections as C,heapq
import zstandard as z
from fr_screen import WORD
PHONE=re.compile(r'(?<![\d.,])(?:\+33[.\s-]?[1-9](?:[.\s-]?\d{2}){4}|0[1-9](?:[. -]\d{2}){4})(?![\d.,])')
EMAIL=re.compile(r'(?i)(?<!\w)[\w.+-]{1,60}@[a-z\d-]+(?:\.[a-z\d-]+)*\.[a-z]{2,12}\b')
def audit(path,dir):
 p=Path(path);out=Path(dir);out.mkdir(parents=True,exist_ok=True)
 seen=set();hs=set();weighted=C.Counter();wordsby=C.Counter();recordsby=C.Counter();flags=C.defaultdict(C.Counter); sam={};sortkey=lambda k:hashlib.sha256(('French-source-qualitative-v1::'+k).encode()).hexdigest()
 nf=0;bad=0;num=words=0;e=0;checks=C.Counter();authors=C.Counter();works=C.Counter()
 with p.open('rb') as raw,z.ZstdDecompressor().stream_reader(raw) as rr,(out/'privacy-and-era-holds.jsonl').open('w') as hold:
  for line in io.TextIOWrapper(rr,encoding='utf8'):
   d=json.loads(line);s=d['source'];g=d['genre'];t=d['text'];i=d['id'];n=len(WORD.findall(t));num+=1;words+=n;recordsby[s]+=1;wordsby[s]+=n;weighted[g]+=n
   if s=='tierslivre.net / François Bon' and str(d.get('original_id',''))=='1956':checks['essay_not_literary_fiction']+=1
   if g=='fiction' and d.get('sampling_work_id') is not None:
    works[(s,str(d['sampling_work_id']))]+=n
    for a in (d.get('sampling_author_keys') or []):authors[a]+=n
   if str(d.get('original_id','')) in {'hal-02172500','hal-03670214','hal-04042139','hal-05022432','hal-05511143'}:checks['HAL_rights_or_version_quarantine']+=1
   if i in seen:checks['repeated_id']+=1
   hh=hashlib.sha256(t.encode()).hexdigest()
   if hh in hs:checks['repeated_sha']+=1
   if hh!=d['sha256']:checks['bad_sha']+=1
   if n!=d['words']:checks['bad_wordcount']+=1
   if U.normalize('NFC',t)!=t:checks['bad_NFC']+=1
   if not all(k in d for k in ('id','source','genre','license','text','original_id','words','sha256','country','date')):checks['schema']+=1
   hs.add(hh);seen.add(i)
   ef=[]
   if s=='claire/FREDSum' and not d.get('year'):ef.append('1974_plus_source_without_dated_document_link')
   if (g in ('discussion','speech') and (EMAIL.search(t) or PHONE.search(t))):ef.append('possible_private_direct_contact_in_text')
   if s=='wikinews' and d.get('year') in (2005,2025) and 'publication-date regime' not in d['license']:ef.append('exact_regime_transition_date_unverified')
   if ef:
    for x in ef:flags[s][x]+=n
    hold.write(json.dumps({'source':s,'original_id':d['original_id'],'id':i,'words':n,'flags':ef},ensure_ascii=False)+'\n')
   # Stable 2 samples per source, with hash and 1 reduced extract internally for actual content review.
   ky=sortkey(i);ls=sam.setdefault(s,[])
   if len(ls)<2 or ky<ls[-1][0]:
    ls.append((ky,{'source':s,'genre':g,'id':i,'title':str(d.get('title') or '')[:120],'peek':t[:320],'sample_sha':hashlib.sha256(t[:320].encode()).hexdigest()}));ls.sort(key=lambda x:x[0]);ls[:]=ls[:2]
 with (out/'internal-source-audit-sample.jsonl').open('w') as f:
  for s,ls in sorted(sam.items()):
   for _,v in ls:f.write(json.dumps(v,ensure_ascii=False)+'\n')
 if any(v>160000 for v in works.values()):checks['literary_work_cap']+=1
 if any(v>450000 for v in authors.values()):checks['literary_author_cap']+=1
 report={'maximum_known_literary_author_words':max(authors.values(),default=0),'maximum_known_literary_work_words':max(works.values(),default=0),'input':p.name,'input_sha256':hashlib.file_digest(p.open('rb'),'sha256').hexdigest(),'independently_recounted_words':words,'rows':num,'by_genre':weighted,'ids_unique':len(seen),'text_sha_unique':len(hs),'checks':checks,'source_rights_era_contact_flag_words':flags,'sample_sources':len(sam)}
 (out/'independent-surface-recheck.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)); print({k:v for k,v in report.items() if k!='source_rights_era_contact_flag_words'},flush=True)
if __name__=='__main__':audit(*sys.argv[1:])
