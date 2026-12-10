"""Nonbinding normative diagnostics; does NOT assert the historical lemmatizer."""
import hashlib,sys,tarfile,unicodedata,json
from pathlib import Path
src=Path(sys.argv[1])
H=lambda b:hashlib.sha256(b).hexdigest()
with src.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()=='ea90ece2b164b47f5f9916d6d14a748b9ad87ab15111036b8710acc009d09505'
terms=('metakognit','koordinationsstor','koordinationszahl','konstruktionswerkstoff','partizipialkonstrukt')
matches={k:[] for k in terms}
h=hashlib.sha256();tot=N=0
with tarfile.open(src,'r|gz') as f:
 for m in f:
  if not m.name.endswith('-words.txt'):continue
  name=m.name
  with f.extractfile(m) as fo:
   for row in fo:
    h.update(row);N+=1;a,b,q=row.decode('utf-8').rstrip('\n').split('\t');tot+=int(q)
    norm=''.join(c for c in unicodedata.normalize('NFKD',b.casefold()) if 'a'<=c<='z')
    for s in terms:
     if s in norm:matches[s].append([int(a),b,int(q),H(row)])
  break
assert (N,tot)==(510064,7883994)
print(json.dumps(dict(raw_member=name,raw_member_SHA=h.hexdigest(),raw_form_only=matches,raw_rows=N,raw_mass=tot,approved_producer_reproduced=False,source_cap_claimed=False),ensure_ascii=False,sort_keys=True,indent=2))
