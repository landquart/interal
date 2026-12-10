"""Find archived exact English POS and variant links for proposed BNC caps."""
import gzip,hashlib,json,sys,unicodedata
from pathlib import Path
src=Path(sys.argv[1]);proposals=json.loads(Path(sys.argv[2]).read_text());
with src.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()=='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99'
def normalize(s):return unicodedata.normalize('NFC',s).casefold()
wanted={normalize(x['candidate'].split('\t')[0]) for x in proposals}
entries={w:[] for w in sorted(wanted)}
with gzip.open(src,'rb') as f:
 for i,b in enumerate(f,1):
  z=json.loads(b);n=normalize(z['word']) if 'word' in z else ''
  if z.get('lang_code')=='en' and n in wanted:
   entries[n].append(dict(line=i,sha=hashlib.sha256(b).hexdigest(),word=z.get('word'),pos=z.get('pos'),
       forms=[dict(form=x['form'],tags=x.get('tags',[])) for x in z.get('forms',[]) if x.get('form')],
       alt=[[j.get(t) for t in ('id','alt_of','form_of','tags')] for j in z.get('senses',[])]))
assert i==1499161
print(json.dumps(entries,ensure_ascii=False,indent=2,sort_keys=True))
