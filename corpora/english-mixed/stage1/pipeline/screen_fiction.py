"""Optional, no-raw-text sensitivity check: can a whole-book five-million-word pool meet a stricter age policy? Not a territorial copyright opinion or a second corpus."""
import argparse,csv
import json
from pathlib import Path
import build
def catalog(path):
 if path.suffix!='.tsv':
  yield from build.zlines(path);return
 with path.open() as f:
  for r in csv.DictReader(f,delimiter='\t'):
   yield {'id':r['id'],'words':int(r['words']),'rights_author_dates':r['death_years'].split(','),'genre':'fiction'}
def measure(paths,cutoff):
 rows={}; allbooks=[]
 for path in paths:
  for d in catalog(path):
   if d['genre']!='fiction':continue
   if d['id'] in rows:raise ValueError('duplicate book')
   rows[d['id']]=1; ys=d.get('rights_author_dates') or []
   if ys and all(str(y).isdigit() and int(y)<=cutoff for y in ys):allbooks.append((d['id'],d['words'],build.rank(d)))
 pool=sum(r[1] for r in allbooks); target=5_000_000; ordered=sorted(allbooks,key=lambda r:(r[2],r[0])); picked=build.tail_subset(ordered,target)
 return dict(max_author_death_year=cutoff,eligible_books=len(allbooks),eligible_words=pool,possible_whole_book_words=sum(r[1] for r in picked),possible_book_count=len(picked),selected_ids=[r[0] for r in picked],caution='Even a more conservative author-date cutoff cannot independently resolve every national or posthumous-edition exception. This is a feasibility certificate, not a second released corpus.')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('paths',nargs='+',type=Path);p.add_argument('--cutoff',type=int,default=1948);p.add_argument('--out',required=True,type=Path);a=p.parse_args();d=measure(a.paths,a.cutoff);a.out.write_text(json.dumps(d,sort_keys=True,indent=2)+'\n');print({k:v for k,v in d.items() if k not in ('selected_ids','caution')})
