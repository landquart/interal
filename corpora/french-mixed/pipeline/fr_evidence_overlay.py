#!/usr/bin/env python3
"""Verify current article versions by canonical fragment hashes; attach vetted recording dates by immutable checkpoint identity."""
import csv,json,hashlib,io,re,datetime
from pathlib import Path
import zstandard as z
from fr_screen import screen
from fr_supplements import adapt,pieces
def digest_file(p):return hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
def iter_jsonl(f):
 with f.open('rb') as src,z.ZstdDecompressor().stream_reader(src) as stream:
  for line in io.TextIOWrapper(stream,encoding='utf-8'):yield json.loads(line)
def load_science(paths):
 allowed=set();dois={};seen=set()
 for path in paths or []:
  for d in iter_jsonl(Path(path)):
   d=adapt(d);key=(d['source'],d['original_id']);doi=(d.get('doi') or '').strip().lower()
   if d['genre']!='science_official':raise ValueError('wrong genre in scientific lock')
   if d.get('original_id') in {'hal-03670214','hal-04042139','hal-05022432','hal-05511143'}:continue
   if doi.startswith('10.4267/dechets-sciences-techniques.') and (not d.get('year') or int(d['year'])<2021):continue
   if doi and doi in dois and dois[doi]!=key:raise ValueError(('competing-scientific-DOI',doi,key,dois[doi]))
   if doi:dois[doi]=key
   for text,n,start,end in pieces(d['text']):
    r=d.copy();r['text']=text;r['words']=n;x,reason,_=screen(r)
    if x:allowed.add((key[0],str(key[1]),x[0]['sha256']))
 return allowed
def load_dates(path):
 dates={}
 if not path:return dates
 for ln in open(path):
  v=json.loads(ln);m=v['date_metadata']; ds=str(m.get('date') or '')
  if not re.fullmatch(r'(?:19|20)[0-9]{2}(?:-[0-9]{2}(?:-[0-9]{2})?)?',ds):continue
  if not 1990<=int(ds[:4])<=2026 or not str(m.get('date_source','')).startswith('https://'):continue
  if v.get('source')!='claire/FREDSum' or v['support']<35 or v['support']<.60*v['query_unique_shingles'] or v['runner_up']>v['support']*.10:continue
  if not re.fullmatch('[0-9a-f]{64}',v['upstream_text_sha256']):continue
  k=v['checkpoint_id']
  if k in dates and dates[k]!=v:raise ValueError(('conflicting-recording-dates',k))
  dates[k]=v
 return dates
def date_ok(d,i,s,o,w):
 v=d.get(i)
 return v if v is not None and v['source']==s and str(v['checkpoint_original_id'])==str(o) and v['checkpoint_words']==w else None
def attach_date(row,v):
 if not v:return
 m=v['date_metadata'];row.update(year=int(m['date'][:4]),date=m['date'],date_evidence=m['date_source'],date_programme=m['programme'],upstream_recording_id=v['recording_id'],upstream_transcript=v['upstream_url'],upstream_transcript_sha256=v['upstream_text_sha256'])
def omega_flags(paths):
 flags=set()
 for name in paths:
  p=Path(name)
  if not p.is_file():raise FileNotFoundError(name)
  with p.open() as f:
   selector=csv.DictReader(f,delimiter='\t') if p.suffix=='.tsv' else (json.loads(l) for l in f if l.strip())
   for v in selector:flags.add((v['source'],str(v['original_id'])))
 return flags

