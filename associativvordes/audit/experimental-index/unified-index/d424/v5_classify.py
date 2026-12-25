"""Classify individual existing v5 membership WITNESSES, not truth of whole lexemes.
Usage: python v5_classify.py /path/to/associativvordes/family-index-v5 source_tree.txt production_tree.txt outdir
Trees from git ls-tree -r <pinned commit> -- associativvordes/family-index-v5; original or production member blobs accepted.
Bitmap per shard: insertion order of family keys then row lists within each family, four 2-bit values per byte LSB first.
0 component only, 1 family contains lexical relation records but not matched on same language + lowercased word,
2 explicitly named child spelling and language, 3 manual_override component evidence. None infer target meaning.
"""
import sys,gzip,json,hashlib,collections,pathlib,io,sqlite3
from concurrent.futures import ProcessPoolExecutor
root,old,new,out=map(pathlib.Path,sys.argv[1:5]);out.mkdir(exist_ok=True)
def tree(f):return {s.split('\t')[1].strip().split('family-index-v5/',1)[-1]:s.split('\t')[0].split()[-1] for s in f.read_text().splitlines()}
T=tree(old);U=tree(new);lang='de en es fr it ru'.split()
def get(p):
 b=(root/p).read_bytes();h=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest();assert h in (T[p],U[p]),(p,h);return json.loads(gzip.decompress(b))
def main(i):
 name=f'{i:02x}.json.gz';f=get('families/'+name);R=[]
 for l in lang:
  p='members/'+l+'/'+name;data=get(p);stats=collections.Counter();counts=[0]*4;bits=bytearray();n=0;H=hashlib.sha256()
  for fid,rows in data.items():
   a=f[fid];ev=a.get('relation_evidence',[]);explicit={str(e.get('word','')).lower() for e in ev if e.get('language')==l and e.get('word')};raw={e.get('word') for e in ev if e.get('language')==l};allnames={str(e.get('word','')).lower() for e in ev}
   for r in rows:
    types={v.get('type') for c in r.get('components',[]) for v in c.get('evidence',[])};w=r['word'];manual='manual_override' in types or any(c.get('manual_override') for c in r.get('components',[]));c=3 if manual else 2 if w.lower() in explicit else 1 if ev else 0
    if w in raw:stats['raw_explicit']+=1
    if r.get('normalized') in explicit:stats['normalized_explicit']+=1
    if w.lower() in allnames:stats['any_language_same_spelling']+=1
    if a.get('source')=='surface_singleton' and 'compound_morphology' in types:stats['surface_component']+=1
    if a.get('source')=='wiktionary_non_proto_etymology':stats['wiktionary_family']+=1
    counts[c]+=1
    if n%4==0:bits.append(0)
    bits[-1]|=c<<(2*(n%4));n+=1;H.update((fid+'\t'+r['lemma_id']+'\n').encode())
  R.append((p,T[p],U[p],n,counts,stats,H.hexdigest(),bits.hex()))
 return R
if __name__=='__main__':
 with ProcessPoolExecutor(2) as ex:
  for i,rs in enumerate(ex.map(main,range(256))):
   (out/f'{i:02x}.json').write_text(json.dumps(rs,separators=(',',':')))
