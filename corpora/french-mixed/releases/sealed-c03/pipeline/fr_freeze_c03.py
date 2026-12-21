#!/usr/bin/env python3
"""Seal the user-authorized real-volume C03 corpus. Remove exclusively the three verified post-lock rows; never insert any new row."""
import sys,json,hashlib,io,zstandard as z,collections as C,os
from pathlib import Path
C03='3d337327b102d4bba3e5b3940faf41052f790ba1c617159adfcffd3d0f1bffe0'
DROP={('tierslivre.net / François Bon','1956'):(482,'personal essay, not contemporary fiction'),('wikivoyage','30710'):(389,'verified French Wikipedia copied passage'),('wikivoyage','28867'):(215,'verified French Wikipedia copied passage')}
def main(src,to):
 src=Path(src);to=Path(to);to.mkdir(parents=True,exist_ok=True)
 if hashlib.file_digest(src.open('rb'),'sha256').hexdigest()!=C03:raise ValueError('pre-freeze C03 corpus changed')
 hold=[];count=0;total=0;g=C.Counter();sources=C.Counter();regions=C.Counter();years=C.Counter()
 tmp=to/'frozen.partial.zst';out=to/'fr_mixed_46124167.jsonl.zst'
 with src.open('rb') as f,z.ZstdDecompressor().stream_reader(f) as reader,tmp.open('wb') as b,z.ZstdCompressor(level=7,write_checksum=True).stream_writer(b) as writer:
  for line in io.BufferedReader(reader):
   d=json.loads(line);k=(d['source'],str(d['original_id']))
   if k in DROP:
    n,reason=DROP[k];assert d['words']==n,(d['id'],d['words'],n);hold.append({'source':k[0],'original_id':k[1],'id':d['id'],'words':n,'sha256':d['sha256'],'reason':reason});continue
   if 'ND' in str(d.get('license','')).upper().split() and d.get('distribution') in ('no-redistribution','local-only'):raise ValueError('restricted record lacks recipe separation')
   writer.write(line);count+=1;n=d['words'];total+=n;g[d['genre']]+=n;sources[d['source']]+=n;regions[d.get('country') or 'not documented']+=n;years[str(d.get('year') or 'no individual year')]+=n
 exp={k:v[0] for k,v in DROP.items()}
 assert { (x['source'],x['original_id']):x['words'] for x in hold}==exp and len(hold)==3
 assert count==233463 and total==46124167,(count,total)
 tmp.replace(out);sumf=hashlib.file_digest(out.open('rb'),'sha256').hexdigest()
 est={'status':'owner-authorized real-volume freeze; no quota padding','input_C03_sha256':C03,'file':out.name,'records':count,'words':total,'by_genre':g,'by_source':sources,'source_named_count':len(sources),'region_as_supplied':regions,'year_as_supplied':years,'after_freeze_exclusions':hold,'sha256':sumf,'bytes':out.stat().st_size,'count_definition':'surface words matching the pinned French tokenizer; annotated IPM denominator established separately.','removed_rows':3,'removed_words':1086}
 (to/'fr_mixed_statistics.json').write_text(json.dumps(est,ensure_ascii=False,indent=2));(to/'mask.ids').write_text(''.join(x['id']+'\n' for x in hold));print(json.dumps({k:est[k] for k in ('records','words','by_genre','sha256','bytes')},ensure_ascii=False),flush=True)
if __name__=='__main__':main(*sys.argv[1:])

