from extract import *
from collections import Counter
import csv
def rows(p):
 with z.open(p,'rt',encoding='utf8') as f:
  for line in f:yield json.loads(line)
def inv(i):
 p=Path(f's{i}.zst')
 while not p.exists():time.sleep(2)
 with z.open(f'a{i}.zst','wt',encoding='utf8') as f:
  for r in rows(str(p)):
   del r['text']
   print(json.dumps(r,ensure_ascii=False,separators=(',',':')),file=f)
if __name__=='__main__':
 for i in ids:
  inv(i);print(i,flush=True)
