exec(open(__file__.replace('r23glemm.py','r23.py')).read().split('rx=re.compile')[0])
import bz2,zipfile,io,glob,unicodedata
z=zipfile.ZipFile(glob.glob('/workspace/scratch/*/interal641/data/Interal/GLeMM*')[0]);lock=json.loads(z.read('source-lock.json'))['artifacts'];out={};stats={}
def nf(s):return unicodedata.normalize('NFC',s).lower()
maps={'J':'A','ADJ':'A','NOUN':'N','VERB':'V','ADV':'R'}
aliases=collections.defaultdict(set)
for l,w,p in M:aliases[l,nf(w),nf(p)].add((w,p))
for l,g in [('en','eng'),('fr','fra'),('de','deu'),('it','ita'),('es','esp'),('ru','rus')]:
 key=f'GLeMM/{g}/defs.tsv.bz2';raw=z.read(key);assert hashlib.sha256(raw).hexdigest()==next(s['sha256'] for s in lock if s['path']==key)
 c=collections.Counter();got=[]
 for i,b in enumerate(bz2.decompress(raw).decode().splitlines()[1:],2):
  row=b.split('\t');c['rows']+=1
  if len(row)!=9:continue
  p,pp,w,cp,_,_,_,de,le=row
  for w0,p0 in aliases.get((l,w,p),()):
   if len(aliases[l,w,p])!=1:continue
   if not any((maps.get(a,a),maps.get(y,y))==(cp,pp) for a,y in pos[l,w0,p0]):continue
   c['exact_pos']+=1
   if not re.search(r'(?<!\w)'+re.escape(p)+r'(?!\w)',nf(le)) and not re.search(r'(?<!\w)'+re.escape(p)+r'(?!\w)',nf(de)):continue
   got.append([i,w0,p0,cp,pp,de,le,parents[l,p0],sorted(M[l,w0,p0])])
 out[l]=got;stats[l]=[dict(c),len(got)];print(l,stats[l],flush=True)
json.dump(out,open('/tmp/r23-glemm-local.json','w'),ensure_ascii=False);json.dump(stats,open('/tmp/r23-glemm-stats.json','w'))
