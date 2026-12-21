#!/usr/bin/env python3
"""Identify whole literary works across their chapters. Never use an opaque chapter ID to reset a book or author cap."""
import re,unicodedata as U,json,io
import zstandard as z
def norm(x):return ' '.join(U.normalize('NFC',str(x)).casefold().split())
def auth(x):
 if isinstance(x,str):
  if x.startswith('['):
   try:x=json.loads(x)
   except ValueError:pass
  if isinstance(x,str):x=[x] if x.strip() else []
 if not isinstance(x,list):return []
 return sorted(set(norm(str(t.get('name') or '') if isinstance(t,dict) else t) for t in x if str(t).strip()))
def work(d):
 s=d['source'];orig=str(d.get('original_id') or d.get('source_id') or d['id']);title=norm(d.get('title') or '')
 if s.startswith('Kaosfantasy /') and str(d.get('owner_document_id') or d['id']).startswith('fr-fiction-kaoseto-'):
  # old source_id may be the same XHTML name for different novels.
  wid=str(d.get('owner_document_id') or d['id'])
  if not wid.startswith('fr-fiction-kaoseto-'):wid=str(d['id'])
  m=re.match(r'(fr-fiction-kaoseto-[^:]+):',wid)
  if m:return m[1]
  if ' — ' in title:return title.split(' — ',1)[0]
 if s.startswith('Florent Villard / Mandriva GPL release'):return orig.split('#',1)[0]
 if s=='editions.ptilouk.net' and title=='apérocalypse':return 'Apérocalypse'
 if s=='tierslivre.net / François Bon':
  # Author's index treats each separately titled narrative as a distinct work.
  return orig
 if d.get('literary_work_id') or d.get('book_id') or d.get('work_title'):
  return str(d.get('literary_work_id') or d.get('book_id') or d.get('work_title'))
 return orig
def fiction_keys(folder):
 out={}
 with (folder/'clean.zst').open('rb') as f,z.ZstdDecompressor().stream_reader(f) as reader:
  for line in io.TextIOWrapper(reader,encoding='utf-8'):
   d=json.loads(line)
   if d['genre']!='fiction':continue
   out[d['id']]=(work(d),auth(d.get('author')))
 return out

