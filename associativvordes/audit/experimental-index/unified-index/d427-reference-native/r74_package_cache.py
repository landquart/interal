"""Small reproducibility slices of opaque word keys; no dictionary headword lists or documents published."""
import gzip,json,pathlib,hashlib
M=[]
for l in 'en de fr es it ru'.split():
 a=json.loads(gzip.decompress(pathlib.Path('r73-cache-'+l+'.json.gz').read_bytes()))
 for j in range(0,len(a),1700):
  n=f'r74-cache-{l}-{j//1700}.json.gz';b=gzip.compress(json.dumps(a[j:j+1700],separators=(',',':')).encode(),mtime=0);pathlib.Path(n).write_bytes(b);M.append([n,hashlib.sha256(b).hexdigest()])
pathlib.Path('r74-cache-parts.json').write_text(json.dumps(M,indent=2)+'\n');print(len(M))
