"""Look up neighbours only of actual family members in countries with primary-stage nonfull proof."""
from pathlib import Path
import bz2,csv,gzip,zipfile,hashlib,json,sys,sqlite3,collections
db,archive,udir=sys.argv[1:];c=sqlite3.connect(db);seeds=collections.defaultdict(dict);hits=collections.defaultdict(dict)
for fid,l,w in c.execute("select distinct f.id,g.lang,e.word from national_derivative_gate g join current_boundary_eligible_family f on f.id=g.family_id join model m on m.family=f.id and m.language=g.lang join current_boundary_entry e on e.model=m.id where g.state='not_full_proved'"):seeds[l].setdefault(w.casefold(),set()).add(fid)
def take(l,u,v,res,line,raw):
 u,v=u.casefold(),v.casefold()
 if u==v:return
 for base,child in ((u,v),(v,u)):
  if base in seeds[l]:
   for fid in seeds[l][base]:hits[fid,l,base,child].setdefault(res,(line,hashlib.sha256(raw.rstrip(b'\r\n')).hexdigest()))
pins=json.load(open('r38-resource-evidence.json'))['uder']['resources'];sha=lambda f:hashlib.file_digest(open(f,'rb'),'sha256').hexdigest();assert sha(archive)=='192fc1cb8b9521f68c57b6b80d4afad50e94fe0847c3da11bab2a7fc1c3ecd40'
with zipfile.ZipFile(archive) as z:
 for lf,l in zip('eng deu fra esp ita rus'.split(),'en de fr es it ru'.split()):
  for tag in ('pairs','defs'):
   n='GLeMM/'+lf+'/'+tag+'.tsv.bz2'
   with bz2.BZ2File(z.open(n)) as f:
    next(f)
    for i,b in enumerate(f,2):
     x=b.decode().split('\t');take(l,x[0],x[2],n,i,b)
for name,m in pins.items():
 l=m['lang'];f=Path(udir)/(name+'.tsv.gz');assert sha(f)==m['sha'];node={}
 with gzip.open(f,'rt') as s:
  for b in s:
   if b.strip():r=b.rstrip('\n').split('\t');node[r[0]]=r[2]
 with gzip.open(f,'rb') as s:
  for i,b in enumerate(s,1):
   if b.strip():
    r=b.decode().rstrip('\n').split('\t')
    if r[6] in node:take(l,node[r[6]],r[2],name,i,b)
out=[dict(family=f,language=l,seed=b,related=w,rows=refs) for (f,l,b,w),refs in sorted(hits.items())];Path('r61-gated-neighbors.PRIVATE.json').write_text(json.dumps(out,ensure_ascii=False));print(len(out),sum(any(not k.startswith('GLeMM') for k in x['rows']) for x in out),[(x['seed'],x['related']) for x in out if x['language'] in ('it','fr','ru')][:45])
