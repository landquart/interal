"""Private-to-public extraction. Read local approved FR complete address frames, Italian fixed token frames, the original upstream German frequency table and WordNet; return only checked aggregates."""
import hashlib,json,math,zipfile,sqlite3
from pathlib import Path
H=Path('.');src=H/'r46-private/de_full.txt';b=src.read_bytes();assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()=='3cf3e8dab323da161e41d7c13869c839d52e66e8'
terms={'pulmo','pulmos','pulmones','hepar','hepars','hepata','pulmonal','pulmonologie'};counts={w:0 for w in terms};mass=0;minv=None;nr=0
for ln in b.decode().splitlines():
 w,v=ln.rsplit(' ',1);v=int(v);nr+=1;mass+=v;minv=v if minv is None else min(minv,v)
 if w.casefold() in counts:counts[w.casefold()]+=v
assert (mass,nr,minv)==(156169536,1157685,1) and sum(counts[w] for w in ('pulmo','pulmos','pulmones'))==0
z=zipfile.ZipFile('wordnet.zip')
get=lambda p,n:next(x for x in z.read('wordnet/data.'+p).splitlines() if x.startswith(n.encode()+b' '))
noun=get('noun','05387544');adj=get('adj','02935115');assert b'pulmonary' in adj and b'\\ 05387544 n ' in adj
raw19=json.load(open('r19-named-donors.json'));assert all(not any(x['target_synset']=='05387544-n' for x in raw19[k]) for k in ['ordinary','hybrid']);assert not any(x['target']=='05387544-n' for x in json.load(open('r22-bound-full.json'))['rows'])
def rec(l,w,nfile,ys):
 a=json.load(open(nfile));d=a['hits'][w];s=d['sample'];n=len(s);k=len(ys);N=a['N'];M=d['M'];p=k/n;z=1.96;low=M*(p+z*z/(2*n)-z*math.sqrt(p*(1-p)/n+z*z/(4*n*n)))/(1+z*z/n)*1e6/N;assert low>=3
 return dict(lang=l,word=w,N=N,M=M,n=n,positive_indices=ys,min_scope_ipm=low,source=a['source'],addresses_sha=hashlib.sha256(json.dumps([row[1:-1] for row in s],ensure_ascii=False,separators=(',',':')).encode()).hexdigest())
rows=[rec('fr','poumon','r48-fr-complete.PRIVATE.json',[0,3,6,9,12,13,16,17,19,21,22,24,27,28,29,31,32,33,34,37,38,39,41,42,44,45,46,48,51,52,53,55,56,58,59]),rec('it','polmone','r47-it.PRIVATE.json',[1,2,3,4,5,6,8,9,10,11,12,14,15,16,18,19,21,22,23,24,25,26,27,28,29,30,32,33,34,35,36,37,38,39,40,41,43,45,46,47,48,49,50,51,52,53,54,55,57,58,59])]
fr=json.load(open('r48-fr-complete.PRIVATE.json'));assert len(fr['block_hashes'])==1425
c=sqlite3.connect('ruwordnet.db');ru={s:c.execute('select s.lemma,sy.title from sense s join synset sy on sy.id=s.synset_id where s.id=?',(s,)).fetchone() for s in ('109361-N-141352','8763-N-116426')}
out={'r19_r22_leads':[0,0],'target':'05387544-n','wordnet_line':hashlib.sha256(noun).hexdigest(),'reverse_adj':'02935115-a','reverse_adj_line':hashlib.sha256(adj).hexdigest(),'fr_verified_count':len(fr['block_hashes']),'fr_manifest_hash':hashlib.sha256(json.dumps(fr['block_hashes'],sort_keys=True,separators=(',',':')).encode()).hexdigest(),'de_original':{'repository':'hermitdave/FrequencyWords','commit':'525f9b560de45753a5ea01069454e72e9aa541c6','file':'content/2018/de/de_full.txt','git_blob':'3cf3e8dab323da161e41d7c13869c839d52e66e8','sha256':hashlib.sha256(b).hexdigest(),'types':nr,'tokens':mass,'minimum':minv,'forms':counts},'primary_scope':rows,'ru_wordnet':ru}
Path('r54-lung-evidence.json').write_text(json.dumps(out,ensure_ascii=False,indent=2,sort_keys=True)+'\n');print([(r['lang'],r['min_scope_ipm']) for r in rows])
