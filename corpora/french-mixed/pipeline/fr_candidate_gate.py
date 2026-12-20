#!/usr/bin/env python3
"""Source-version gates and conservative candidate privacy/period review; outputs IDs and counts only, no text samples."""
import argparse,hashlib,io,json,re,unicodedata as U,collections as C,os
from pathlib import Path
import zstandard as z
from fr_verify_corpus import EMAIL,PHONE
from fr_balance import fixed_license
def gate(d):
 s=d['source'];g=d['genre'];t=d['text'];o=str(d['original_id']);l=[]
 if s=='ia_author_fiction' and o=='NouvellesGiroux':l.append('conflicting_CC_ND_book_versus_archive')
 if s=='claire/FREDSum' and not d.get('year'):l.append('undated_1974_plus_interview_set')
 if g in ('discussion','speech') and (EMAIL.search(t) or PHONE.search(t)):l.append('possible_contact_in_interaction')
 if s=='wikinews' and d.get('year') in (2005,2025):
  fixed_license(d)
  if 'publication-date regime' not in d['license']:l.append('year_at_regime_transition_without_exact_date')
 return l
def run(folder):
 folder=Path(folder);hfile=folder/'candidate-holds.jsonl';tmp=hfile.with_suffix('.tmp');qc=C.defaultdict(C.Counter); metas=C.defaultdict(C.Counter)
 with open(folder/'clean.zst','rb') as fi,z.ZstdDecompressor().stream_reader(fi) as rr,open(tmp,'w') as w:
  for line in io.TextIOWrapper(rr,encoding='utf8'):
   d=json.loads(line);s=d['source'];k=s+'|'+str(d.get('license'))+'|'+str(d.get('distribution') or '')
   metas[k]['records']+=1;metas[k]['words']+=d['words'];metas[k]['lid_rows_populated']+=int(d.get('lang_confidence') is not None)
   fl=gate(d)
   if not fl:continue
   for f in fl:qc[s+'|'+f]['records']+=1;qc[s+'|'+f]['words']+=d['words']
   w.write(json.dumps({'id':d['id'],'reasons':fl},ensure_ascii=False,separators=(',',':'))+'\n')
 tmp.replace(hfile);qn=folder/'candidate-holds-statistics.json';qn.write_text(json.dumps({'input_sha256':hashlib.file_digest(open(folder/'clean.zst','rb'),'sha256').hexdigest(),'flags':qc,'source_rights_records':metas},ensure_ascii=False,indent=2));print(folder.name,dict(qc),flush=True)
if __name__=='__main__':
 for p in __import__('sys').argv[1:]:run(p)
