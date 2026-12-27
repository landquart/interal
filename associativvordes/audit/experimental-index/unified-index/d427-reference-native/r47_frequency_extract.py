"""Extract only requested lemma observations from 30 rank lists pinned to an actual main revision. A missing row is not a measured zero. Accepts any local corpus-root/pins/terms paths."""
import json,sys,pathlib,hashlib
def run(base,pins,terms,out):
 base=pathlib.Path(base);pins=json.load(open(pins));wanted={l:set(v.casefold().split()) for l,v in json.load(open(terms)).items()};result=[]
 for row in pins['files']:
  l,f,h=row['language'],row['file'],row['git_blob'];path=base/l/f
  if not path.exists():path=base/f
  if not path.exists():continue
  b=path.read_bytes();assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==h,(l,f)
  data=json.loads(b);words={}
  for rank,obj in data.items():
   assert isinstance(obj,dict)
   for w,v in obj.items():
    if w.casefold() in wanted[l] and float(v)>0:words.setdefault(w.casefold(),[]).append([rank,w,v])
  result.append(dict(language=l,file=f,git_blob=h,rows=len(data),hits=words))
 pathlib.Path(out).write_text(json.dumps({'commit':pins['commit'],'files':result},ensure_ascii=False,sort_keys=True,indent=2)+'\n');print(len(result))
if __name__=='__main__':run(*sys.argv[1:])
