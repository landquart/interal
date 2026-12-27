"""Small morphology/rank evidence supplement. Do not copy raw user dictionaries or corpus passages."""
from pathlib import Path
import gzip,zipfile,hashlib,json,sqlite3
H=Path('.');srcs=[json.load(open('r49-'+k+'-freq.local.json')) for k in ('legacy','new')];assert srcs[0]['commit']==srcs[1]['commit']
z=zipfile.ZipFile('wordnet.zip');line=next(x for x in z.read('wordnet/data.noun').splitlines() if x.startswith(b'05385534 '));assert b' 02543149 a ' in line;adj=next(x for x in z.read('wordnet/data.adj').splitlines() if x.startswith(b'02740380 '));assert b'hepatic' in adj and b'\\ 05385534 n' in adj
c=sqlite3.connect('ruwordnet.db');ru={s:c.execute('select s.lemma,sy.title from sense s join synset sy on sy.id=s.synset_id where s.id=?',(s,)).fetchone() for s in ('10197-N-123826','4030-N-102401','165899-N-827065','165898-N-827063','109619-N-123826')}
orig=json.load(open('r19-named-donors.json'));x19={k:sum(r['target_synset']=='05385534-n' for r in orig[k]) for k in ('ordinary','hybrid')};x22=sum(x['target']=='05385534-n' for x in json.load(open('r22-bound-full.json'))['rows']);assert sum(x19.values())==x22==0
rows=sorted(srcs[0]['files']+srcs[1]['files'],key=lambda x:(x['language'],x['file']));out=dict(commit=srcs[0]['commit'],files=rows,wordnet_organ_pin=hashlib.sha256(line).hexdigest(),wordnet_hepatic_pin=hashlib.sha256(adj).hexdigest(),ruwordnet=ru,r19=x19,r22=x22)
(H/'r50-liver-evidence.json.gz').write_bytes(gzip.compress(json.dumps(out,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode(),mtime=0))
